import type { ReactNode } from "react";

// Page title on the left, action buttons on the right.
export default function PageHeader({ title, actions }: { title: string; actions?: ReactNode }) {
  return (
    <div className="d-flex align-items-center justify-content-between gap-2 mb-3">
      <h1 className="h4 mb-0">{title}</h1>
      {actions && <div className="d-flex gap-2">{actions}</div>}
    </div>
  );
}
