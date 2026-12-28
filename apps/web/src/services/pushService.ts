import { apiRequest } from "@/services/apiClient";

export function isWebPushSupported(): boolean {
  return (
    typeof window !== "undefined" &&
    "Notification" in window &&
    "serviceWorker" in navigator &&
    "PushManager" in window
  );
}

function urlBase64ToUint8Array(base64String: string): Uint8Array<ArrayBuffer> {
  const padding = "=".repeat((4 - (base64String.length % 4)) % 4);
  const base64 = (base64String + padding).replace(/-/g, "+").replace(/_/g, "/");
  const rawData = window.atob(base64);
  const buffer = new ArrayBuffer(rawData.length);
  const outputArray = new Uint8Array(buffer);
  for (let i = 0; i < rawData.length; ++i) {
    outputArray[i] = rawData.charCodeAt(i);
  }
  return outputArray;
}

export const pushService = {
  getVapidPublicKey() {
    return apiRequest<{ public_key: string; configured: boolean }>("/notifications/vapid-public-key", {
      skipAuth: true,
    });
  },

  async subscribeCustomerPush(): Promise<{ status: "enabled" | "denied" | "unsupported" | "unconfigured" }> {
    if (!isWebPushSupported()) {
      return { status: "unsupported" };
    }

    const permission = await window.Notification.requestPermission();
    if (permission !== "granted") {
      return { status: "denied" };
    }

    const keyResp = await pushService.getVapidPublicKey();
    if (!keyResp.configured || !keyResp.public_key) {
      return { status: "unconfigured" };
    }

    const reg = await navigator.serviceWorker.register("/sw.js");
    await navigator.serviceWorker.ready;

    let sub = await reg.pushManager.getSubscription();
    if (!sub) {
      sub = await reg.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: urlBase64ToUint8Array(keyResp.public_key),
      });
    }

    const json = sub.toJSON();
    if (!json.endpoint || !json.keys?.p256dh || !json.keys?.auth) {
      throw new Error("Browser returned incomplete push subscription keys");
    }

    await apiRequest("/notifications/subscriptions", {
      method: "POST",
      body: JSON.stringify({
        endpoint: json.endpoint,
        keys: {
          p256dh: json.keys.p256dh,
          auth: json.keys.auth,
        },
        user_agent: navigator.userAgent.slice(0, 280),
      }),
    });

    return { status: "enabled" };
  },

  async unsubscribeCustomerPush(): Promise<void> {
    if (!isWebPushSupported()) return;
    const reg = await navigator.serviceWorker.getRegistration("/sw.js");
    const sub = await reg?.pushManager.getSubscription();
    if (sub) {
      await apiRequest("/notifications/subscriptions", {
        method: "DELETE",
        body: JSON.stringify({ endpoint: sub.endpoint }),
      });
      await sub.unsubscribe();
    }
  },
};
