import { useAuth } from "../context/AuthContext";

// Red count next to "Reminders". Shows nothing when no reminder is overdue.
export default function OverdueBadge() {
  const { me } = useAuth();
  const count = me?.overdue_reminders ?? 0;
  if (count === 0) return null;
  return (
    <span className="badge rounded-pill text-bg-danger ms-auto" aria-label={`${count} overdue reminders`}>
      {count}
    </span>
  );
}
