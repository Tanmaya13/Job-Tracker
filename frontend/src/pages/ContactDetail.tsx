import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { api, errorMessage } from "../api";
import ConfirmDialog from "../components/ConfirmDialog";
import NotFound from "../components/NotFound";
import Skeleton from "../components/Skeleton";
import StatusTag from "../components/StatusTag";
import { useToast } from "../context/ToastContext";
import { CONTACT_ROLES } from "../status";
import type { ContactDetail } from "../types";
import { useLoad } from "../useLoad";
import { useTitle } from "../useTitle";
import ContactFormModal from "./ContactFormModal";

// key={id} gives each contact fresh state (open modals) when the URL id changes.
export default function ContactDetailPage() {
  const { id } = useParams();
  return <DetailBody key={id} id={id} />;
}

function DetailBody({ id }: { id: string | undefined }) {
  const navigate = useNavigate();
  const { showToast } = useToast();
  const { data, error, reload } = useLoad(() => api.get<ContactDetail>(`contact/${id}`), [id]);
  const [editing, setEditing] = useState(false);
  const [confirmingDelete, setConfirmingDelete] = useState(false);
  const [deleting, setDeleting] = useState(false);
  useTitle(data ? data.name : "Contact");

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
  if (!data) return <Skeleton lines={6} height={24} />;

  const contact = data;

  async function remove() {
    setDeleting(true);
    try {
      await api.del(`contact/${id}`);
      showToast("Contact deleted", { kind: "success" });
      navigate("/contacts");
    } catch (e) {
      showToast(errorMessage(e),{ kind: "error" });
      setDeleting(false);
      setConfirmingDelete(false);
    }
  }

  const rows: [string, React.ReactNode][] = [
    ["Role", CONTACT_ROLES[contact.role] ?? contact.role],
    ["Company", contact.company?.name ?? "—"],
    ["Email", contact.email ? <a href={`mailto:${contact.email}`}>{contact.email}</a> : "—"],
    ["Phone", contact.phone ? <a href={`tel:${contact.phone}`}>{contact.phone}</a> : "—"],
    [
      "LinkedIn",
      contact.linkedin_url ? (
        <a href={contact.linkedin_url} target="_blank" rel="noopener noreferrer">
          {contact.linkedin_url}
        </a>
      ) : (
        "—"
      ),
    ],
    ["Notes", contact.notes || "—"],
  ];

  return (
    <>
      <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-3">
        <h1 className="h4 mb-0">{contact.name}</h1>
        <div className="d-flex gap-2">
          <button type="button" className="btn btn-sm btn-outline-secondary" onClick={() => setEditing(true)}>
            Edit
          </button>
          <button type="button" className="btn btn-sm btn-outline-danger" onClick={() => setConfirmingDelete(true)}>
            Delete
          </button>
        </div>
      </div>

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

      <section className="dash-card p-3 mb-3">
        <h2 className="h6">Linked applications</h2>
        {contact.applications.length === 0 && <p className="text-muted-jt mb-0">Not linked to any application yet.</p>}
        <ul className="list-unstyled mb-0">
          {contact.applications.map((a) => (
            <li key={a.id} className="d-flex align-items-center justify-content-between gap-2 py-1">
              <Link to={`/applications/${a.id}`}>
                {a.company_name} · {a.role_title}
              </Link>
              <StatusTag status={a.status} />
            </li>
          ))}
        </ul>
      </section>

      <ContactFormModal
        show={editing}
        contact={contact}
        onSaved={() => {
          setEditing(false);
          reload();
        }}
        onClose={() => setEditing(false)}
      />
      <ConfirmDialog
        show={confirmingDelete}
        title="Delete contact?"
        body={`Delete ${contact.name}? This cannot be undone.`}
        busy={deleting}
        onConfirm={remove}
        onCancel={() => setConfirmingDelete(false)}
      />
    </>
  );
}
