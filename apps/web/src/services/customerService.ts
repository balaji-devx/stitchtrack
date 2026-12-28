import { apiRequest } from "@/services/apiClient";
import {
  Attachment,
  CustomerNotificationItem,
  CustomerOrderRequest,
  CustomerOrderSummary,
  CustomerOrderTracking,
  OfferingPublic,
  SpecificationEntry,
} from "@/types/api";

export const customerService = {
  listActiveOfferings() {
    return apiRequest<OfferingPublic[]>("/offerings", { skipAuth: true });
  },

  getOfferingDetail(offeringId: string) {
    return apiRequest<OfferingPublic>(`/offerings/${offeringId}`, { skipAuth: true });
  },

  submitOrderRequest(payload: {
    offering_id: string;
    quantity: number;
    requested_completion_date: string;
    customer_name: string;
    customer_phone: string;
    customer_email: string;
    additional_instructions?: string;
    specifications: SpecificationEntry[];
  }) {
    return apiRequest<CustomerOrderRequest>("/customer/requests", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  uploadAttachment(requestId: string, file: File) {
    const formData = new FormData();
    formData.append("file", file);
    return apiRequest<Attachment>(`/customer/requests/${requestId}/attachments`, {
      method: "POST",
      body: formData,
    });
  },

  listMyRequests() {
    return apiRequest<CustomerOrderRequest[]>("/customer/requests");
  },

  listMyOrders() {
    return apiRequest<CustomerOrderSummary[]>("/customer/orders");
  },

  getOrderTracking(orderId: string) {
    return apiRequest<CustomerOrderTracking>(`/customer/orders/${orderId}/tracking`);
  },

  listNotifications() {
    return apiRequest<CustomerNotificationItem[]>("/notifications/history");
  },
};
