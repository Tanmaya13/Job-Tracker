import { useRef, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { api, ApiError } from "../api";
import FormField from "../components/FormField";
import NotFound from "../components/NotFound";
import PageHeader from "../components/PageHeader";
import Skeleton from "../components/Skeleton";
import { GENERIC_ERROR } from "../constants";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { offerFollowUpAfterCreate } from "../followUp";
import { todayInAppZone } from "../format";
import { PRIORITIES, SOURCES, STATUSES, WORK_MODES } from "../status";
import type { Application, ApplicationCreated, Page, Resume, Saved } from "../types";
import { useLoad } from "../useLoad";
import { useTitle } from "../useTitle";

type Contact = { id: number; name: string };

// Everything the inputs show, as text. Converted to the API body in `save`.
type Values = {
  company: string;
  roleTitle: string;
  jobUrl: string;
  source: string;
  status: string;
  dateApplied: string;
  location: string;
  workMode: string;
  salaryRange: string;
  resumeId: string;
  priority: string;
  contactIds: number[];
  notes: string;
};

function emptyValues(): Values {
  return {
    company: "",
    roleTitle: "",
    jobUrl: "",
    source: "other",
    status: "applied",
    dateApplied: todayInAppZone(),
    location: "",
    workMode: "",
    salaryRange: "",
    resumeId: "",
    priority: "med",
    contactIds: [],
    notes: "",
  };
}

function valuesFrom(a: Application): Values {
  return {
    company: a.company.name,
    roleTitle: a.role_title,
    jobUrl: a.job_url,
    source: a.source,
    status: a.status,
    dateApplied: a.date_applied ?? "",
    location: a.location,
    workMode: a.work_mode,
    salaryRange: a.salary_range,
    resumeId: a.resume ? String(a.resume.id) : "",
    priority: a.priority,
    contactIds: a.contact_ids,
    notes: a.notes,
  };
}

type Lookups = { companies: string[]; resumes: Resume[]; contacts: Contact[]; application: Application | null };

function FormBody({ id, lookups }: { id: string | undefined; lookups: Lookups }) {
  const navigate = useNavigate();
  const { refreshMe } = useAuth();
  const { showToast } = useToast();
  const isEdit = id !== undefined;

  const [values, setValues] = useState<Values>(lookups.application ? valuesFrom(lookups.application) : emptyValues());
  const [saving, setSaving] = useState(false);
  const sending = useRef(false); // blocks a second submit before the button has re-rendered as disabled
  const [message, setMessage] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string[]>>({});

  function set<K extends keyof Values>(key: K, value: Values[K]) {
    setValues((old) => ({ ...old, [key]: value }));
  }

  // Props shared by the plain text inputs and selects.
  function bind(key: Exclude<keyof Values, "contactIds">) {
    return {
      value: values[key],
      onChange: (e: { target: { value: string } }) => set(key, e.target.value),
    };
  }

  function toggleContact(contactId: number) {
    const ids = values.contactIds;
    set("contactIds", ids.includes(contactId) ? ids.filter((c) => c !== contactId) : [...ids, contactId]);
  }

  async function save(event: FormEvent) {
    event.preventDefault();
    if (sending.current) return;
    sending.current = true;
    setSaving(true);
    setMessage("");
    setFieldErrors({});

    const body = {
      company_name: values.company.trim(),
      role_title: values.roleTitle.trim(),
      job_url: values.jobUrl.trim(),
      source: values.source,
      date_applied: values.dateApplied || null,
      location: values.location.trim(),
      work_mode: values.workMode,
      salary_range: values.salaryRange.trim(),
      resume_id: values.resumeId ? Number(values.resumeId) : null,
      priority: values.priority,
      notes: values.notes,
      contact_ids: values.contactIds,
    };

    try {
      if (isEdit) {
        const result = await api.put<Saved<Application>>(`application/${id}`, body); // never sends status
        showToast("Saved", { kind: "success" });
        navigate(`/applications/${result.data.id}`);
      } else {
        const result = await api.post<ApplicationCreated>("application", { ...body, status: values.status });
        navigate(`/applications/${result.data.id}`);
        offerFollowUpAfterCreate(showToast, navigate, refreshMe, result);
      }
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

  // The API's messages for one field, as FormField wants them.
  const errorsFor = (field: string): string[] | undefined => {
    const list = fieldErrors[field];
    return Array.isArray(list) ? list : undefined;
  };

  return (
    <>
      <PageHeader title={isEdit ? "Edit application" : "New application"} />
      <form onSubmit={save} noValidate className="dash-card p-3" style={{ maxWidth: 720 }}>
        {message && (
          <div className="alert alert-danger" role="alert">
            {message}
          </div>
        )}

        <FormField label="Company" name="company_name" error={errorsFor("company_name")}>
          <input id="company_name" className="form-control" list="company-list" autoComplete="off" required {...bind("company")} />
          <datalist id="company-list">
            {lookups.companies.map((name) => (
              <option key={name} value={name} />
            ))}
          </datalist>
        </FormField>

        <FormField label="Role title" name="role_title" error={errorsFor("role_title")}>
          <input id="role_title" className="form-control" required {...bind("roleTitle")} />
        </FormField>

        <FormField label="Job link" name="job_url" error={errorsFor("job_url")}>
          <input id="job_url" type="url" className="form-control" {...bind("jobUrl")} />
        </FormField>

        <FormField label="Source" name="source" error={errorsFor("source")}>
          <select id="source" className="form-select" {...bind("source")}>
            {Object.entries(SOURCES).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </FormField>

        {!isEdit && (
          <FormField label="Status" name="status" error={errorsFor("status")}>
            <select id="status" className="form-select" {...bind("status")}>
              {STATUSES.map((s) => (
                <option key={s.value} value={s.value}>
                  {s.label}
                </option>
              ))}
            </select>
          </FormField>
        )}

        <FormField label="Date applied" name="date_applied" error={errorsFor("date_applied")}>
          <input id="date_applied" type="date" className="form-control" max={todayInAppZone()} {...bind("dateApplied")} />
        </FormField>

        <FormField label="Location" name="location" error={errorsFor("location")}>
          <input id="location" className="form-control" {...bind("location")} />
        </FormField>

        <FormField label="Work mode" name="work_mode" error={errorsFor("work_mode")}>
          <select id="work_mode" className="form-select" {...bind("workMode")}>
            <option value="">Not set</option>
            {Object.entries(WORK_MODES).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </FormField>

        <FormField label="Salary range" name="salary_range" error={errorsFor("salary_range")}>
          <input id="salary_range" className="form-control" {...bind("salaryRange")} />
        </FormField>

        <FormField label="Resume" name="resume_id" error={errorsFor("resume_id")}>
          <select id="resume_id" className="form-select" {...bind("resumeId")}>
            <option value="">None</option>
            {lookups.resumes.map((r) => (
              <option key={r.id} value={r.id}>
                {r.label}
              </option>
            ))}
          </select>
        </FormField>

        <FormField label="Priority" name="priority" error={errorsFor("priority")}>
          <select id="priority" className="form-select" {...bind("priority")}>
            {Object.entries(PRIORITIES).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </FormField>

        <FormField label="Contacts" name="contact_ids" error={errorsFor("contact_ids")}>
          <div id="contact_ids" role="group">
            {lookups.contacts.length === 0 && <div className="text-muted-jt">No contacts yet.</div>}
            {lookups.contacts.map((c) => (
              <div className="form-check" key={c.id}>
                <input
                  id={`contact-${c.id}`}
                  className="form-check-input"
                  type="checkbox"
                  checked={values.contactIds.includes(c.id)}
                  onChange={() => toggleContact(c.id)}
                />
                <label className="form-check-label" htmlFor={`contact-${c.id}`}>
                  {c.name}
                </label>
              </div>
            ))}
          </div>
        </FormField>

        <FormField label="Notes" name="notes" error={errorsFor("notes")}>
          <textarea id="notes" className="form-control" rows={4} {...bind("notes")} />
        </FormField>

        <div className="d-flex gap-2">
          <button type="submit" className="btn btn-primary" disabled={saving}>
            Save
          </button>
          <Link to={isEdit ? `/applications/${id}` : "/applications"} className="btn btn-outline-secondary">
            Cancel
          </Link>
        </div>
      </form>
    </>
  );
}

// Loads the lists the form needs (and the application when editing), then shows the form.
export default function ApplicationForm() {
  const { id } = useParams();
  useTitle(id ? "Edit application" : "New application");

  const { data, error, reload } = useLoad<Lookups>(async () => {
    const [companies, resumes, contacts, application] = await Promise.all([
      api.post<Page<{ id: number; name: string }>>("company/list", { page_size: 200, order_by: "name" }),
      api.post<Page<Resume>>("resume/list", { page_size: 200, order_by: "label" }),
      api.post<Page<Contact>>("contact/list", { page_size: 200, order_by: "name" }),
      id ? api.get<Application>(`application/${id}`) : Promise.resolve(null),
    ]);
    return {
      companies: companies.results.map((c) => c.name),
      resumes: resumes.results,
      contacts: contacts.results,
      application,
    };
  }, [id]);

  if (error?.status === 404) return <NotFound />;
  if (error) {
    return (
      <div className="dash-card p-4 text-center">
        <p className="mb-2">{error.message}</p>
        <button type="button" className="btn btn-primary" onClick={reload}>
          Try again
        </button>
      </div>
    );
  }
  if (!data) return <Skeleton lines={8} height={24} />;
  return <FormBody key={id ?? "new"} id={id} lookups={data} />;
}
