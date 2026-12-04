import { STATUSES, statusColors } from "../status";

// A coloured pill for an application status. `label` overrides the default label.
export default function StatusTag({ status, label }: { status: string; label?: string }) {
  const { bg, fg } = statusColors(status);
  const text = label ?? STATUSES.find((s) => s.value === status)?.label ?? status;
  return (
    <span className="status-tag" style={{ background: bg, color: fg }}>
      {text}
    </span>
  );
}
