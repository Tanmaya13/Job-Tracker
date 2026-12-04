import { useState, type FormEvent } from "react";
import { Link } from "react-router";
import { Trash2 } from "lucide-react";
import { api, errorMessage } from "../api";
import ConfirmDialog from "../components/ConfirmDialog";
import PageHeader from "../components/PageHeader";
import Skeleton from "../components/Skeleton";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatDateTime, toDateTimeInput } from "../format";
import type { Application, Page, Reminder } from "../types";
import { useLoad } from "../useLoad";
import { useTitle } from "../useTitle";

const DONE_SHOWN = 20;

function listReminders(state: string, order_type: string) {
  return api.post<Page<Reminder>>("reminder/list", { state, page_size: 200, order_by: "due_at", order_type });
}

function loadSections() {
  return Promise.all([listReminders("overdue", "asc"), listReminders("upcoming", "asc"), listReminders("done", "desc")]);
}

export default function Reminders() {
  useTitle("Reminders");
  const { refreshMe } = useAuth();
  const { showToast } = useToast();
  const { data, error, reload } = useLoad(loadSections, []);
  // If the applications fail to load, "General" still works and a hint offers a retry.
  const apps = useLoad(() => api.post<Page<Application>>("application/list", { page_size: 200, order_by: "company" }), []);

  const [busy, setBusy] = useState(false);
  const [deleting, setDeleting] = useState<Reminder | null>(null);
  const [doneOpen, setDoneOpen] = useState(false);
  const [showAllDone, setShowAllDone] = useState(false);
  const [title, setTitle] = useState("");
  const [dueAt, setDueAt] = useState("");
  const [applicationId, setApplicationId] = useState("");

  // Runs one API call, then reloads the sections and the overdue badge. Returns true if the call worked.
  async function run(call: () => Promise<unknown>) {
    setBusy(true);
    try {
      await call();
    } catch (e) {
      showToast(errorMessage(e),{ kind: "error" });
      setBusy(false);
      return false;
    }
    reload();
    try {
      await refreshMe(); // the change worked; a failed badge refresh is not worth an error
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
    if (busy || !title.trim() || !dueAt) return;
    const body = { application_id: applicationId ? Number(applicationId) : null, title: title.trim(), due_at: dueAt };
    if (await run(() => api.post("reminder", body))) {
      setTitle("");
      setDueAt("");
      setApplicationId("");
    }
  }

  function row(r: Reminder) {
    return (
      <li key={r.id} className="d-flex justify-content-between align-items-start gap-2 py-2 border-top">
        <div className="form-check">
          <input
            id={`reminder-${r.id}`}
            type="checkbox"
            className="form-check-input"
            checked={r.done}
            disabled={busy}
            aria-label={`Mark ${r.title} ${r.done ? "not done" : "done"}`}
            onChange={() => toggleDone(r)}
          />
          <span className={r.done ? "text-decoration-line-through" : ""}>{r.title}</span>
          <div className="text-muted-jt small">
            {r.application ? (
              <Link to={`/applications/${r.application.id}`}>
                {r.application.company_name} · {r.application.role_title}
              </Link>
            ) : (
              "General"
            )}
            {" · "}
            <span className="num">{formatDateTime(r.due_at)}</span>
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
  }

  function body() {
    if (error && !data) {
      return (
        <div className="dash-card p-4 text-center">
          <p className="mb-2">{error.message}</p>
          <button type="button" className="btn btn-primary" onClick={reload}>
            Try again
          </button>
        </div>
      );
    }
    if (!data) return <Skeleton lines={6} height={24} />;
    const [overdue, upcoming, done] = data;
    const doneRows = showAllDone ? done.results : done.results.slice(0, DONE_SHOWN);
    return (
      <>
        {error && (
          <div className="alert alert-danger d-flex align-items-center justify-content-between gap-2" role="alert">
            <span>{error.message}</span>
            <button type="button" className="btn btn-sm btn-primary" onClick={reload}>
              Try again
            </button>
          </div>
        )}
        <section className="dash-card p-3 mb-3">
          <h2 className="h6 text-danger">Overdue ({overdue.count})</h2>
          {overdue.results.length === 0 && <p className="text-muted-jt mb-0">Nothing overdue.</p>}
          <ul className="list-unstyled mb-0">{overdue.results.map(row)}</ul>
        </section>
        <section className="dash-card p-3 mb-3">
          <h2 className="h6">Upcoming ({upcoming.count})</h2>
          {upcoming.results.length === 0 && <p className="text-muted-jt mb-0">Nothing coming up.</p>}
          <ul className="list-unstyled mb-0">{upcoming.results.map(row)}</ul>
        </section>
        <section className="dash-card p-3 mb-3">
          <h2 className="h6 mb-0">
            <button
              type="button"
              className="btn btn-link p-0 text-reset text-decoration-none fw-bold"
              aria-expanded={doneOpen}
              onClick={() => setDoneOpen(!doneOpen)}
            >
              Done ({done.count})
            </button>
          </h2>
          {doneOpen && (
            <>
              <ul className="list-unstyled mb-0 mt-2">{doneRows.map(row)}</ul>
              {showAllDone && done.count > done.results.length && (
                <p className="text-muted-jt small mt-2 mb-0">
                  Showing the latest {done.results.length} of {done.count}
                </p>
              )}
              {!showAllDone && done.results.length > DONE_SHOWN && (
                <button type="button" className="btn btn-sm btn-outline-secondary mt-2" onClick={() => setShowAllDone(true)}>
                  Show all
                </button>
              )}
            </>
          )}
        </section>
      </>
    );
  }

  return (
    <>
      <PageHeader title="Reminders" />
      <section className="dash-card p-3 mb-3">
        <h2 className="h6">Add a reminder</h2>
        <form onSubmit={add} className="d-flex flex-wrap gap-2 align-items-end">
          <div>
            <label htmlFor="reminder_title" className="form-label mb-1">
              Title
            </label>
            <input id="reminder_title" className="form-control form-control-sm" value={title} onChange={(e) => setTitle(e.target.value)} />
          </div>
          <div>
            <label htmlFor="reminder_due" className="form-label mb-1">
              Due date and time
            </label>
            <input
              id="reminder_due"
              type="datetime-local"
              className="form-control form-control-sm"
              value={dueAt}
              onChange={(e) => setDueAt(e.target.value)}
            />
          </div>
          <div>
            <label htmlFor="reminder_application" className="form-label mb-1">
              Application (optional)
            </label>
            <select
              id="reminder_application"
              className="form-select form-select-sm"
              value={applicationId}
              disabled={apps.loading}
              onChange={(e) => setApplicationId(e.target.value)}
            >
              <option value="">General</option>
              {apps.data?.results.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.company.name} · {a.role_title}
                </option>
              ))}
            </select>
            {apps.error && (
              <div className="text-danger small">
                Could not load applications.{" "}
                <button type="button" className="btn btn-link btn-sm p-0 align-baseline" onClick={apps.reload}>
                  Try again
                </button>
              </div>
            )}
          </div>
          <button type="submit" className="btn btn-sm btn-primary" disabled={busy}>
            Add reminder
          </button>
        </form>
      </section>
      {body()}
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
    </>
  );
}
