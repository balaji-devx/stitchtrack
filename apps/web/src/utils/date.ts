const APP_TZ = import.meta.env.VITE_APP_TIMEZONE || "Asia/Kolkata";

export function formatBusinessDateTime(iso: string | null | undefined): string {
  if (!iso) return "Not yet estimated";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return new Intl.DateTimeFormat("en-IN", {
    timeZone: APP_TZ,
    dateStyle: "medium",
    timeStyle: "short",
  }).format(d);
}

export function formatBusinessDate(isoOrDate: string | null | undefined): string {
  if (!isoOrDate) return "Pending";
  const d = new Date(isoOrDate);
  if (Number.isNaN(d.getTime())) return isoOrDate;
  return new Intl.DateTimeFormat("en-IN", {
    timeZone: APP_TZ,
    dateStyle: "medium",
  }).format(d);
}
