import { useRef, useState, type FormEvent } from "react";
import { Pencil, Trash2 } from "lucide-react";
import { api, ApiError, errorMessage } from "../api";
import ConfirmDialog from "../components/ConfirmDialog";
import FormField from "../components/FormField";
import PageHeader from "../components/PageHeader";
import Skeleton from "../components/Skeleton";
import { GENERIC_ERROR } from "../constants";
import { useToast } from "../context/ToastContext";
import { formatDate } from "../format";
import type { HuntSettings, Page, Resume, Saved } from "../types";
import { useLoad } from "../useLoad";
import { useTitle } from "../useTitle";

type Errors = Record<string, string[]>;

// The form starts from the loaded settings, so it is only drawn once they have arrived.
function HuntForm({ initial }: { initial: HuntSettings }) {
  const { showToast } = useToast();
  const [startDate, setStartDate] = useState(initial.hunt_start_date ?? "");
  const [resignDate, setResignDate] = useState(initial.resignation_date ?? "");
  const [noticeDays, setNoticeDays] = useState(String(initial.notice_period_days));
  const [lastDay, setLastDay] = useState(initial.last_working_day_override ?? "");
  const [errors, setErrors] = useState<Errors>({});
  const [saving, setSaving] = useState(false);
  const savingRef = useRef(false);

  async function save(event: FormEvent) {
    event.preventDefault();
    if (savingRef.current) return;
    savingRef.current = true;
    setSaving(true);
    setErrors({});
    try {
      const body = {
        hunt_start_date: startDate || null,
        resignation_date: resignDate || null,
        notice_period_days: Number(noticeDays),
        last_working_day_override: lastDay || null,
      };
      const result = await api.put<Saved<HuntSettings>>("hunt-settings", body);
      showToast(result.message, { kind: "success" });
    } catch (e) {
      if (e instanceof ApiError) {
        setErrors(e.fieldErrors);
        showToast(e.message, { kind: "error" });
      } else {
        showToast(GENERIC_ERROR, { kind: "error" });
      }
    }
    savingRef.current = false;
    setSaving(false);
  }

  return (
    <section className="dash-card p-3 mb-3">
      <h2 className="h6">Hunt dates</h2>
      <form onSubmit={save} noValidate>
        <FormField label="Hunt start date" name="hunt_start_date" error={errors.hunt_start_date}>
          <input id="hunt_start_date" type="date" className="form-control" value={startDate} onChange={(e) => setStartDate(e.target.value)} />
        </FormField>
        <FormField label="Resignation date" name="resignation_date" error={errors.resignation_date}>
          <input id="resignation_date" type="date" className="form-control" value={resignDate} onChange={(e) => setResignDate(e.target.value)} />
        </FormField>
        <FormField label="Notice period (days)" name="notice_period_days" error={errors.notice_period_days}>
          <input
            id="notice_period_days"
            type="number"
            min={1}
            className="form-control"
            value={noticeDays}
            onChange={(e) => setNoticeDays(e.target.value)}
          />
        </FormField>
        <FormField label="Last working day override" name="last_working_day_override" error={errors.last_working_day_override}>
          <input id="last_working_day_override" type="date" className="form-control" value={lastDay} onChange={(e) => setLastDay(e.target.value)} />
        </FormField>
        <button type="submit" className="btn btn-primary" disabled={saving}>
          Save settings
        </button>
      </form>
    </section>
  );
}

function HuntCard() {
  const { data, error, reload } = useLoad(() => api.get<HuntSettings>("hunt-settings"), []);
  if (error && !data) {
    return (
      <section className="dash-card p-3 mb-3">
        <p className="mb-2">{error.message}</p>
        <button type="button" className="btn btn-primary" onClick={reload}>
          Try again
        </button>
      </section>
    );
  }
  if (!data) return <Skeleton lines={4} height={24} />;

  return <HuntForm initial={data} />;
}

function ResumesCard() {
  const { showToast } = useToast();
  const { data, error, reload } = useLoad(
    () => api.post<Page<Resume>>("resume/list", { page_size: 200, order_by: "uploaded_on", order_type: "desc" }),
    [],
  );
  const [label, setLabel] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [fileKey, setFileKey] = useState(0); // changing it empties the file input
  const [errors, setErrors] = useState<Errors>({});
  const [uploading, setUploading] = useState(false);
  const uploadingRef = useRef(false);

  const [editingId, setEditingId] = useState<number | null>(null);
  const [editLabel, setEditLabel] = useState("");
  const [deleting, setDeleting] = useState<Resume | null>(null);
  const [busy, setBusy] = useState(false);
  const busyRef = useRef(false);

  async function upload(event: FormEvent) {
    event.preventDefault();
    if (uploadingRef.current) return;
    uploadingRef.current = true;
    setUploading(true);
    setErrors({});
    try {
      const form = new FormData();
      form.append("label", label);
      if (file) form.append("file", file);
      const result = await api.upload<Saved<Resume>>("resume", form);
      showToast(result.message, { kind: "success" });
      setLabel("");
      setFile(null);
      setFileKey(fileKey + 1);
      reload();
    } catch (e) {
      if (e instanceof ApiError) {
        setErrors(e.fieldErrors);
        showToast(e.message, { kind: "error" });
      } else {
        showToast(GENERIC_ERROR, { kind: "error" });
      }
    }
    uploadingRef.current = false;
    setUploading(false);
  }

  // Runs a rename or delete once at a time. Returns true if it worked.
  async function run(call: () => Promise<{ message?: string }>) {
    if (busyRef.current) return false;
    busyRef.current = true;
    setBusy(true);
    let ok = false;
    try {
      const result = await call();
      if (result?.message) showToast(result.message, { kind: "success" });
      reload();
      ok = true;
    } catch (e) {
      showToast(errorMessage(e),{ kind: "error" });
    }
    busyRef.current = false;
    setBusy(false);
    return ok;
  }

  async function rename(event: FormEvent, resume: Resume) {
    event.preventDefault();
    if (await run(() => api.put(`resume/${resume.id}`, { label: editLabel }))) setEditingId(null);
  }

  function row(resume: Resume) {
    if (editingId === resume.id) {
      return (
        <li key={resume.id} className="py-2 border-top">
          <form className="d-flex gap-2" onSubmit={(e) => rename(e, resume)}>
            <input
              className="form-control form-control-sm"
              aria-label="Resume label"
              value={editLabel}
              onChange={(e) => setEditLabel(e.target.value)}
            />
            <button type="submit" className="btn btn-sm btn-primary" disabled={busy}>
              Save
            </button>
            <button type="button" className="btn btn-sm btn-outline-secondary" onClick={() => setEditingId(null)}>
              Cancel
            </button>
          </form>
        </li>
      );
    }
    return (
      <li key={resume.id} className="d-flex justify-content-between align-items-center gap-2 py-2 border-top">
        <div>
          <a href={`/api/v1/resume/${resume.id}/download`}>{resume.label}</a>
          <div className="text-muted-jt small">
            Uploaded <span className="num">{formatDate(resume.uploaded_on)}</span>
          </div>
        </div>
        <div className="d-flex gap-1">
          <button
            type="button"
            className="btn btn-sm btn-outline-secondary"
            aria-label={`Rename ${resume.label}`}
            onClick={() => {
              setEditingId(resume.id);
              setEditLabel(resume.label);
            }}
          >
            <Pencil size={16} aria-hidden="true" />
          </button>
          <button type="button" className="btn btn-sm btn-outline-danger" aria-label={`Delete ${resume.label}`} onClick={() => setDeleting(resume)}>
            <Trash2 size={16} aria-hidden="true" />
          </button>
        </div>
      </li>
    );
  }

  return (
    <section className="dash-card p-3 mb-3">
      <h2 className="h6">Resumes</h2>
      {error && !data && (
        <p>
          {error.message}{" "}
          <button type="button" className="btn btn-link p-0 align-baseline" onClick={reload}>
            Try again
          </button>
        </p>
      )}
      {!data && !error && <Skeleton lines={2} height={24} />}
      {data && data.results.length === 0 && <p className="text-muted-jt">No resumes uploaded yet.</p>}
      {data && <ul className="list-unstyled mb-3">{data.results.map(row)}</ul>}

      <form onSubmit={upload} className="border-top pt-3">
        <FormField label="Label" name="resume_label" error={errors.label}>
          <input id="resume_label" className="form-control" value={label} onChange={(e) => setLabel(e.target.value)} />
        </FormField>
        <FormField label="File" name="resume_file" error={errors.file}>
          <input
            key={fileKey}
            id="resume_file"
            type="file"
            accept=".pdf,.doc,.docx"
            className="form-control"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          />
        </FormField>
        <button type="submit" className="btn btn-primary" disabled={uploading}>
          Upload resume
        </button>
      </form>

      <ConfirmDialog
        show={deleting !== null}
        title="Delete resume?"
        body={`Delete "${deleting?.label ?? ""}"? This cannot be undone.`}
        busy={busy}
        onConfirm={async () => {
          if (deleting) await run(() => api.del(`resume/${deleting.id}`));
          setDeleting(null);
        }}
        onCancel={() => setDeleting(null)}
      />
    </section>
  );
}

export default function Settings() {
  useTitle("My hunt settings");
  return (
    <>
      <PageHeader title="My hunt settings" />
      <HuntCard />
      <ResumesCard />
    </>
  );
}
