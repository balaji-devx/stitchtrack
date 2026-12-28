from datetime import datetime, timedelta, timezone
import pytest

from app.core.exceptions import ValidationDomainError
from app.models.orders import Order
from app.models.production import PhaseEvent, WorkflowPhase
from app.models.resources import Machine
from app.schemas.production import PhaseTransitionRequest
from app.schemas.resources import MachineDowntimeIn
from app.services.machine_service import record_machine_downtime
from app.services.notification_service import enqueue_phase_transition_notification
from app.services.production_service import transition_order_phase
from app.models.auth import User


def test_disallowed_phase_transition_rejected_and_rework_preserved(db_session):
    supervisor = db_session.query(User).filter(User.email == "supervisor@stitchtrack.dev").first()
    order = db_session.query(Order).filter(Order.order_reference == "ST-1001").first()
    # ST-1001 starts in 'stitching'
    final_phase = db_session.query(WorkflowPhase).filter(WorkflowPhase.code == "final_completion").first()
    finishing_phase = db_session.query(WorkflowPhase).filter(WorkflowPhase.code == "finishing").first()
    qc_phase = db_session.query(WorkflowPhase).filter(WorkflowPhase.code == "quality_inspection").first()
    rework_phase = db_session.query(WorkflowPhase).filter(WorkflowPhase.code == "alteration_rework").first()

    # Cannot jump directly from stitching -> final_completion
    with pytest.raises(ValidationDomainError):
        transition_order_phase(
            db_session,
            supervisor,
            order.id,
            PhaseTransitionRequest(to_phase_id=final_phase.id, reason="Skip QC"),
        )

    # Permitted: stitching -> finishing -> quality_inspection -> alteration_rework -> quality_inspection
    transition_order_phase(db_session, supervisor, order.id, PhaseTransitionRequest(to_phase_id=finishing_phase.id))
    transition_order_phase(db_session, supervisor, order.id, PhaseTransitionRequest(to_phase_id=qc_phase.id))
    rework_ev = transition_order_phase(
        db_session, supervisor, order.id, PhaseTransitionRequest(to_phase_id=rework_phase.id, reason="Sleeve adjustment")
    )
    assert rework_ev.is_rework is True

    # Repeat back to QC without losing earlier history
    transition_order_phase(db_session, supervisor, order.id, PhaseTransitionRequest(to_phase_id=qc_phase.id))
    history_count = db_session.query(PhaseEvent).filter(PhaseEvent.order_id == order.id).count()
    assert history_count >= 8


def test_notification_outbox_idempotency(db_session):
    order = db_session.query(Order).filter(Order.order_reference == "ST-1001").first()
    phase = db_session.query(WorkflowPhase).filter(WorkflowPhase.code == "stitching").first()
    ev = db_session.query(PhaseEvent).filter(PhaseEvent.order_id == order.id).first()

    id1 = enqueue_phase_transition_notification(db_session, order=order, phase=phase, phase_event=ev)
    id2 = enqueue_phase_transition_notification(db_session, order=order, phase=phase, phase_event=ev)
    assert id1 == id2


def test_machine_downtime_validation(db_session):
    supervisor = db_session.query(User).filter(User.email == "supervisor@stitchtrack.dev").first()
    machine = db_session.query(Machine).first()
    now = datetime.now(timezone.utc)
    with pytest.raises(ValidationDomainError):
        record_machine_downtime(
            db_session,
            supervisor,
            machine.id,
            MachineDowntimeIn(start_at=now, end_at=now - timedelta(hours=1), reason="Invalid"),
        )
