import { FOLLOW_UP_DAYS } from "./constants";

// Every date and time is shown in the app zone, whatever zone the device is set to.
export const APP_TIME_ZONE = "Asia/Kolkata";

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

const zoneFormat = new Intl.DateTimeFormat("en-GB", {
  timeZone: APP_TIME_ZONE,
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23",
});

// Wall-clock pieces of a moment in IST, as strings: year, month, day, hour, minute.
function istParts(value: string | Date) {
  const parts: Record<string, string> = {};
  for (const p of zoneFormat.formatToParts(new Date(value))) parts[p.type] = p.value;
  return parts;
}

function dayLabel(year: string, month: string, day: string) {
  return `${Number(day)} ${MONTHS[Number(month) - 1]} ${year}`;
}

function timeLabel(hour: string, minute: string) {
  const h = Number(hour);
  return `${h % 12 === 0 ? 12 : h % 12}:${minute} ${h < 12 ? "AM" : "PM"}`;
}

// "2026-12-03" -> "3 Dec 2026". A date-only value has no zone, so it is never shifted.
export function formatDate(value: string): string {
  const [year, month, day] = value.slice(0, 10).split("-");
  return dayLabel(year, month, day);
}

export function formatDateTime(iso: string): string {
  const p = istParts(iso);
  return `${dayLabel(p.year, p.month, p.day)}, ${timeLabel(p.hour, p.minute)}`;
}

export function formatTime(iso: string): string {
  const p = istParts(iso);
  return timeLabel(p.hour, p.minute);
}

// Value for <input type="datetime-local">: "2026-12-03T14:30" (IST wall clock).
export function toDateTimeInput(iso: string): string {
  const p = istParts(iso);
  return `${p.year}-${p.month}-${p.day}T${p.hour}:${p.minute}`;
}

export function todayInAppZone(): string {
  const p = istParts(new Date());
  return `${p.year}-${p.month}-${p.day}`;
}

export function followUpDueAt(now: Date = new Date()): string {
  const due = new Date(now);
  due.setUTCDate(due.getUTCDate() + FOLLOW_UP_DAYS);
  return due.toISOString();
}

export function formatLakhs(value: string | null | undefined): string {
  return value ? `${value} L` : "—";
}

export function formatPercent(value: number | null | undefined): string {
  return value === null || value === undefined ? "—" : `${Math.round(value)}%`;
}
