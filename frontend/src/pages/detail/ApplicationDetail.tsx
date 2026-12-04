import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router";
import { api, errorMessage } from "../../api";
import ConfirmDialog from "../../components/ConfirmDialog";
import NotFound from "../../components/NotFound";
import Skeleton from "../../components/Skeleton";
import StatusTag from "../../components/StatusTag";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { offerFollowUp } from "../../followUp";
import { formatDate } from "../../format";
import { PRIORITIES, SOURCES, STATUSES, WORK_MODES } from "../../status";
import type { ApplicationDetail, StatusChanged } from "../../types";
import { useLoad } from "../../useLoad";
import { useTitle } from "../../useTitle";
import ContactsCard from "./ContactsCard";
import InterviewsCard from "./InterviewsCard";
import OfferCard from "./OfferCard";
import RemindersCard from "./RemindersCard";
import TimelineCard from "./TimelineCard";

function DetailsCard({ application }: { application: ApplicationDetail }) {
  const rows: [string, React.ReactNode][] = [
    ["Source", SOURCES[application.source] ?? application.source],
    ["Date applied", application.date_applied ? formatDate(application.date_applied) : "—"],
    ["Location", application.location || "—"],
    ["Work mode", WORK_MODES[application.work_mode] ?? "—"],
    ["Salary range", application.salary_range || "—"],
    ["Priority", PRIORITIES[application.priority] ?? application.priority],
    [
      "Job link",
      application.job_url ? (
        <a href={application.job_url} target="_blank" rel="noopener noreferrer">
          {application.job_url}
        </a>
      ) : (
        "—"
      ),
    ],
    [
      "Resume",
      application.resume ? <a href={`/api/v1/resume/${application.resume.id}/download`}>{application.resume.label}</a> : "—",
    ],
    ["Notes", application.notes || "—"],
  ];
  return (
    <section className="dash-card p-3 mb-3">
      <h2 className="h6">Details</h2>
      <dl className="mb-0">
        {rows.map(([label, value]) => (
          <div key={label} className="d-flex justify-content-between gap-3 py-1 border-top">
            <dt className="fw-normal text-muted-jt">{label}</dt>
            <dd className="mb-0 text-end text-break">{value}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

// key={id} gives each application fresh state (open forms, pickers) when the URL id changes.
export default function ApplicationDetailPage() {
  const { id } = useParams();
  return <DetailBody key={id} id={id} />;
}

function DetailBody({ id }: { id: string | undefined }) {
  const navigate = useNavigate();
  const { refreshMe } = useAuth();
  const { showToast } = useToast();
  const location = useLocation();
  // location.key changes when something navigates to this same page again (e.g. quick add's follow-up), so reload then.
  const { data, error, reload } = useLoad(() => api.get<ApplicationDetail>(`application/${id}`), [id, location.key]);
  const [changing, setChanging] = useState(false);
  const [confirmingDelete, setConfirmingDelete] = useState(false);
  const [deleting, setDeleting] = useState(false);
  // The status select stays disabled from the click until the reload brings new data.
  useEffect(() => {
    setChanging(false);
  }, [data]);
  useTitle(data ? `${data.company.name} · ${data.role_title}` : "Application");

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

  const application = data;

  async function changeStatus(status: string) {
    setChanging(true);
    try {
      const result = await api.post<StatusChanged>(`application/${id}/status`, { status });
      if (result.follow_up) {
        offerFollowUp(
          showToast,
          { applicationId: application.id, title: result.follow_up.title, dueAt: result.follow_up.due_at },
          () => {
            reload();
            refreshMe().catch(() => {});
          },
        );
      }
      reload(); // header and timeline show the new status; `changing` clears when the new data arrives
    } catch (e) {
      showToast(errorMessage(e),{ kind: "error" });
      setChanging(false);
    }
  }

  async function remove() {
    setDeleting(true);
    try {
      await api.del(`application/${id}`);
      refreshMe().catch(() => {}); // its reminders are deleted too, so the overdue badge may change
      showToast("Application deleted", { kind: "success" });
      navigate("/applications");
    } catch (e) {
      showToast(errorMessage(e),{ kind: "error" });
      setDeleting(false);
      setConfirmingDelete(false);
    }
  }

  return (
    <>
      <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-3">
        <div>
          <h1 className="h4 mb-1">
            {application.company.name} · {application.role_title}
          </h1>
          <StatusTag status={application.status} label={application.status_label} />
        </div>
        <div className="d-flex flex-wrap align-items-end gap-2">
          <div>
            <label htmlFor="status_select" className="form-label mb-1">
              Status
            </label>
            <select
              id="status_select"
              className="form-select form-select-sm"
              value={application.status}
              disabled={changing}
              onChange={(e) => changeStatus(e.target.value)}
            >
              {STATUSES.map((s) => (
                <option key={s.value} value={s.value}>
                  {s.label}
                </option>
              ))}
            </select>
          </div>
          <Link to={`/applications/${application.id}/edit`} className="btn btn-sm btn-outline-secondary">
            Edit
          </Link>
          <button type="button" className="btn btn-sm btn-outline-danger" onClick={() => setConfirmingDelete(true)}>
            Delete
          </button>
        </div>
      </div>

      <div className="row">
        <div className="col-12 col-lg-7">
          <DetailsCard application={application} />
          <InterviewsCard application={application} onChanged={reload} />
          <OfferCard application={application} onChanged={reload} />
        </div>
        <div className="col-12 col-lg-5">
          <TimelineCard application={application} onChanged={reload} />
          <RemindersCard application={application} onChanged={reload} />
          <ContactsCard application={application} onChanged={reload} />
        </div>
      </div>

      <ConfirmDialog
        show={confirmingDelete}
        title="Delete application?"
        body={`Delete ${application.company.name} · ${application.role_title}? This cannot be undone.`}
        busy={deleting}
        onConfirm={remove}
        onCancel={() => setConfirmingDelete(false)}
      />
    </>
  );
}
