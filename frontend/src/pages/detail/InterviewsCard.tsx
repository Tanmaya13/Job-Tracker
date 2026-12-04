import { useRef, useState, type FormEvent } from "react";
import { Modal } from "react-bootstrap";
import { Pencil, Trash2 } from "lucide-react";
import { api, ApiError, errorMessage } from "../../api";
import ConfirmDialog from "../../components/ConfirmDialog";
import FormField from "../../components/FormField";
import { GENERIC_ERROR } from "../../constants";
import { useToast } from "../../context/ToastContext";
import { formatDateTime, toDateTimeInput } from "../../format";
import { INTERVIEW_MODES, OUTCOMES } from "../../status";
import type { ApplicationDetail, Interview } from "../../types";

function startValues(interview: Interview | null) {
  return {
    round_name: interview?.round_name ?? "",
    scheduled_at: interview ? toDateTimeInput(interview.scheduled_at) : "",
    mode: interview?.mode ?? "video",
    interviewers: interview?.interviewers ?? "",
    questions: interview?.questions ?? "",
    self_rating: interview?.self_rating ? String(interview.self_rating) : "",
    outcome: interview?.outcome ?? "pending",
    notes: interview?.notes ?? "",
  };
}

type FormProps = { applicationId: number; interview: Interview | null; onSaved: () => void; onClose: () => void };

function InterviewForm({ applicationId, interview, onSaved, onClose }: FormProps) {
  const [values, setValues] = useState(startValues(interview));
  const [saving, setSaving] = useState(false);
  const sending = useRef(false);
  const [message, setMessage] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string[]>>({});

  function bind(key: keyof typeof values) {
    return { value: values[key], onChange: (e: { target: { value: string } }) => setValues({ ...values, [key]: e.target.value }) };
  }
  const errorsFor = (field: string) => (Array.isArray(fieldErrors[field]) ? fieldErrors[field] : undefined);

  async function save(event: FormEvent) {
    event.preventDefault();
    if (sending.current) return;
    sending.current = true;
    setSaving(true);
    setMessage("");
    setFieldErrors({});
    const body = {
      ...values,
      round_name: values.round_name.trim(),
      self_rating: values.self_rating ? Number(values.self_rating) : null,
    };
    try {
      if (interview) {
        await api.put(`interview/${interview.id}`, body);
      } else {
        await api.post("interview", { ...body, application_id: applicationId });
      }
      onSaved();
    } catch (e) {
      if (e instanceof ApiError) {
        setMessage(e.message);
        setFieldErrors(e.fieldErrors);
      } else {
        setMessage(GENERIC_ERROR);
      }
      sending.current = false;
      setSaving(false);
    }
  }

  return (
    <form onSubmit={save} noValidate>
      <Modal.Body>
        {message && (
          <div className="alert alert-danger" role="alert">
            {message}
          </div>
        )}
        <FormField label="Round name" name="interview_round" error={errorsFor("round_name")}>
          <input id="interview_round" className="form-control" required {...bind("round_name")} />
        </FormField>
        <FormField label="Date and time" name="interview_when" error={errorsFor("scheduled_at")}>
          <input id="interview_when" type="datetime-local" className="form-control" required {...bind("scheduled_at")} />
        </FormField>
        <FormField label="Mode" name="interview_mode" error={errorsFor("mode")}>
          <select id="interview_mode" className="form-select" {...bind("mode")}>
            {Object.entries(INTERVIEW_MODES).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </FormField>
        <FormField label="Interviewers" name="interview_people" error={errorsFor("interviewers")}>
          <input id="interview_people" className="form-control" {...bind("interviewers")} />
        </FormField>
        <FormField label="Questions asked" name="interview_questions" error={errorsFor("questions")}>
          <textarea id="interview_questions" className="form-control" rows={3} {...bind("questions")} />
        </FormField>
        <FormField label="Self-rating" name="interview_rating" error={errorsFor("self_rating")}>
          <select id="interview_rating" className="form-select" {...bind("self_rating")}>
            <option value="">Not rated</option>
            {[1, 2, 3, 4, 5].map((n) => (
              <option key={n} value={n}>
                {n}
              </option>
            ))}
          </select>
        </FormField>
        <FormField label="Outcome" name="interview_outcome" error={errorsFor("outcome")}>
          <select id="interview_outcome" className="form-select" {...bind("outcome")}>
            {Object.entries(OUTCOMES).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </FormField>
        <FormField label="Notes" name="interview_notes" error={errorsFor("notes")}>
          <textarea id="interview_notes" className="form-control" rows={3} {...bind("notes")} />
        </FormField>
      </Modal.Body>
      <Modal.Footer>
        <button type="button" className="btn btn-outline-secondary" onClick={onClose}>
          Cancel
        </button>
        <button type="submit" className="btn btn-primary" disabled={saving}>
          Save
        </button>
      </Modal.Footer>
    </form>
  );
}

export default function InterviewsCard({ application, onChanged }: { application: ApplicationDetail; onChanged: () => void }) {
  const { showToast } = useToast();
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<Interview | null>(null); // null = adding
  const [deleting, setDeleting] = useState<Interview | null>(null);
  const [busy, setBusy] = useState(false);

  function openForm(interview: Interview | null) {
    setEditing(interview);
    setFormOpen(true);
  }

  function saved() {
    setFormOpen(false);
    onChanged();
  }

  async function remove() {
    if (!deleting) return;
    setBusy(true);
    try {
      await api.del(`interview/${deleting.id}`);
      setDeleting(null);
      onChanged();
    } catch (e) {
      showToast(errorMessage(e),{ kind: "error" });
    }
    setBusy(false);
  }

  return (
    <section className="dash-card p-3 mb-3">
      <div className="d-flex justify-content-between align-items-center mb-2">
        <h2 className="h6 mb-0">Interviews</h2>
        <button type="button" className="btn btn-sm btn-outline-primary" onClick={() => openForm(null)}>
          Add interview
        </button>
      </div>
      {application.interviews.length === 0 && <p className="text-muted-jt mb-0">No interviews yet.</p>}
      <ul className="list-unstyled mb-0">
        {application.interviews.map((i) => (
          <li key={i.id} className="d-flex justify-content-between gap-2 py-2 border-top">
            <div>
              <div className="fw-medium">{i.round_name}</div>
              <div className="text-muted-jt">
                {formatDateTime(i.scheduled_at)} · {INTERVIEW_MODES[i.mode] ?? i.mode} · {OUTCOMES[i.outcome] ?? i.outcome}
                {i.self_rating ? ` · Self-rating ${i.self_rating}/5` : ""}
              </div>
              {i.interviewers && <div className="text-muted-jt">With {i.interviewers}</div>}
            </div>
            <div className="d-flex gap-1 align-items-start">
              <button type="button" className="btn btn-sm btn-outline-secondary" aria-label={`Edit interview ${i.round_name}`} onClick={() => openForm(i)}>
                <Pencil size={16} aria-hidden="true" />
              </button>
              <button type="button" className="btn btn-sm btn-outline-danger" aria-label={`Delete interview ${i.round_name}`} onClick={() => setDeleting(i)}>
                <Trash2 size={16} aria-hidden="true" />
              </button>
            </div>
          </li>
        ))}
      </ul>

      <Modal show={formOpen} onHide={() => setFormOpen(false)} centered>
        <Modal.Header closeButton>
          <Modal.Title as="h2" className="h5">
            {editing ? "Edit interview" : "Add interview"}
          </Modal.Title>
        </Modal.Header>
        <InterviewForm applicationId={application.id} interview={editing} onSaved={saved} onClose={() => setFormOpen(false)} />
      </Modal>
      <ConfirmDialog
        show={deleting !== null}
        title="Delete interview?"
        body={`Delete ${deleting?.round_name ?? ""}? This cannot be undone.`}
        busy={busy}
        onConfirm={remove}
        onCancel={() => setDeleting(null)}
      />
    </section>
  );
}
