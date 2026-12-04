import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";

type Props = { icon: LucideIcon; title: string; hint?: string; action?: ReactNode };

// A calm message for a list or page with nothing in it yet.
export default function EmptyState({ icon: Icon, title, hint, action }: Props) {
  return (
    <div className="text-center py-5 px-3">
      <Icon size={32} className="text-muted-jt mb-2" aria-hidden="true" />
      <h2 className="h6 mb-1">{title}</h2>
      {hint && <p className="text-muted-jt mb-3">{hint}</p>}
      {action}
    </div>
  );
}
