import { describe, it, expect, vi, afterEach } from "vitest";
import {
  formatDate,
  formatDateTime,
  formatTime,
  toDateTimeInput,
  todayInAppZone,
  followUpDueAt,
  formatLakhs,
  formatPercent,
} from "./format";

afterEach(() => vi.useRealTimers());

describe("format", () => {
  it("runs_with_the_device_zone_set_to_utc", () => {
    expect(new Date().getTimezoneOffset()).toBe(0);
  });

  it("formats_iso_in_kolkata_whatever_the_device_zone", () => {
    expect(formatDateTime("2026-12-05T09:00:00Z")).toBe("5 Dec 2026, 2:30 PM");
    expect(formatTime("2026-12-05T09:00:00Z")).toBe("2:30 PM");
  });

  it("datetime_input_round_trip_does_not_shift", () => {
    expect(toDateTimeInput("2026-12-05T14:30:00+05:30")).toBe("2026-12-05T14:30");
  });

  it("date_only_is_never_shifted", () => {
    expect(formatDate("2026-12-01")).toBe("1 Dec 2026");
    expect(formatDate("2026-12-03")).toBe("3 Dec 2026");
  });

  it("today_in_app_zone_uses_kolkata", () => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2026-12-02T20:00:00Z"));
    expect(todayInAppZone()).toBe("2026-12-03");
  });

  it("follow_up_is_ten_days_later", () => {
    const due = followUpDueAt(new Date("2026-12-01T10:00:00Z"));
    expect(due).toBe("2026-12-11T10:00:00.000Z");
  });

  it("percent_and_lakhs_handle_null", () => {
    expect(formatPercent(null)).toBe("—");
    expect(formatPercent(38.46)).toBe("38%");
    expect(formatLakhs(null)).toBe("—");
    expect(formatLakhs("")).toBe("—");
    expect(formatLakhs("12.50")).toBe("12.50 L");
  });
});
