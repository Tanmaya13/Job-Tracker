import { useState, type FormEvent } from "react";
import { Trash2 } from "lucide-react";
import { api, errorMessage } from "../../api";
import ConfirmDialog from "../../components/ConfirmDialog";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { formatDateTime, toDateTimeInput } from "../../format";
import type { ApplicationDetail, Reminder } from "../../types";

export default function RemindersCard({ application, onChanged }: { application: ApplicationDetail; onChanged: () => void }) {
  const { refreshMe } = useAuth();
  const { showToast } = useToast();
  const [title, setTitle] = useState("");
  const [dueAt, setDueAt] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [deleting, setDeleting] = useState<Reminder | null>(null);

  // Runs one API call, then reloads the detail and the overdue badge. Returns true if the call worked.
  async function run(call: () => Promise<unknown>): Promise<boolean> {
    setBusy(true);
    try {
      await call();
    } catch (e) {
      showToast(errorMessage(e), { kind: "error" });
      setBusy(false);
      return false;
    }
    onChanged();
    try {
      await refreshMe(); // the save worked; a failed badge refresh is not worth an error
    } catch {
      // ignore
    }
    setBusy(false);
    return true;
  }

  function toggleDone(r: Reminder) {
    return run(() => api.put(`reminder/${r.id}`, { title: r.title, due_at: toDateTimeInput(r.due_at), done: !r.done }));
  }

  async function add(event: FormEvent) {
    event.preventDefault();
    if (busy) return;
    if (!title.trim() || !dueAt) {
      setMessage("Title and due date are required.");
      return;
    }
    setMessage("");
    const worked = await run(() =>
      api.post("reminder", { application_id: application.id, title: title.trim(), due_at: dueAt }),
    );
    // Keep what the user typed when saving failed.
    if (worked) {
      setTitle("");
      setDueAt("");
    }
  }

  const now = Date.now();

  return (
    <section className="dash-card p-3 mb-3">
      <h2 className="h6">Reminders</h2>
      {application.reminders.length === 0 && <p className="text-muted-jt">No reminders yet.</p>}
      <ul className="list-unstyled">
        {application.reminders.map((r) => {
          const overdue = !r.done && new Date(r.due_at).getTime() < now;
          return (
            <li key={r.id} className="d-flex justify-content-between align-items-start gap-2 py-1">
              <div className="form-check">
                <input
                  id={`reminder-${r.id}`}
                  type="checkbox"
                  className="form-check-input"
                  checked={r.done}
                  disabled={busy}
                  aria-label={`Mark ${r.title} done`}
                  onChange={() => toggleDone(r)}
                />
                <label htmlFor={`reminder-${r.id}`} className={`form-check-label ${r.done ? "text-decoration-line-through" : ""}`}>
                  {r.title}
                </label>
                <div className={overdue ? "text-danger" : "text-muted-jt"}>
                  {formatDateTime(r.due_at)}
                  {overdue ? " · Overdue" : ""}
                </div>
              </div>
              <button
                type="button"
                className="btn btn-sm btn-outline-danger"
                aria-label={`Delete reminder ${r.title}`}
                disabled={busy}
                onClick={() => setDeleting(r)}
              >
                <Trash2 size={16} aria-hidden="true" />
              </button>
            </li>
          );
        })}
      </ul>
      <form onSubmit={add} className="d-flex flex-wrap gap-2 align-items-end">
        <div>
          <label htmlFor="new_reminder_title" className="form-label mb-1">
            Reminder
          </label>
          <input id="new_reminder_title" className="form-control form-control-sm" value={title} onChange={(e) => setTitle(e.target.value)} />
        </div>
        <div>
          <label htmlFor="new_reminder_due" className="form-label mb-1">
            Due date and time
          </label>
          <input id="new_reminder_due" type="datetime-local" className="form-control form-control-sm" value={dueAt} onChange={(e) => setDueAt(e.target.value)} />
        </div>
        <button type="submit" className="btn btn-sm btn-outline-primary" disabled={busy}>
          Add reminder
        </button>
      </form>
      {message && (
        <div className="text-danger mt-2" role="alert">
          {message}
        </div>
      )}
      <ConfirmDialog
        show={deleting !== null}
        title="Delete reminder?"
        body={`Delete "${deleting?.title ?? ""}"? This cannot be undone.`}
        busy={busy}
        onConfirm={async () => {
          if (deleting) await run(() => api.del(`reminder/${deleting.id}`));
          setDeleting(null);
        }}
        onCancel={() => setDeleting(null)}
      />
    </section>
  );
}
