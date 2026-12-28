from fastapi import HTTPException, status


class StitchTrackError(HTTPException):
    """Base application error raised by service layers."""

    def __init__(self, status_code: int, detail: str, code: str = "error") -> None:
        super().__init__(status_code=status_code, detail=detail)
        self.code = code


class NotFoundError(StitchTrackError):
    def __init__(self, detail: str = "Resource not found") -> None:
        super().__init__(status_code=status.HTTP_404_NOT_FOUND, detail=detail, code="not_found")


class ForbiddenError(StitchTrackError):
    def __init__(self, detail: str = "You do not have permission to perform this action") -> None:
        super().__init__(status_code=status.HTTP_403_FORBIDDEN, detail=detail, code="forbidden")


class ConflictError(StitchTrackError):
    def __init__(self, detail: str = "Resource conflict") -> None:
        super().__init__(status_code=status.HTTP_409_CONFLICT, detail=detail, code="conflict")


class ValidationDomainError(StitchTrackError):
    def __init__(self, detail: str = "Validation failed") -> None:
        super().__init__(
            status_code=getattr(status, "HTTP_422_UNPROCESSABLE_CONTENT", 422),
            detail=detail,
            code="validation_error",
        )


class UnauthorizedError(StitchTrackError):
    def __init__(self, detail: str = "Authentication required") -> None:
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail,
            code="unauthorized",
        )
