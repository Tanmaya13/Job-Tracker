import { useState } from "react";
import { Link } from "react-router";
import { Users } from "lucide-react";
import EmptyState from "../components/EmptyState";
import PageHeader from "../components/PageHeader";
import Skeleton from "../components/Skeleton";
import { CONTACT_ROLES } from "../status";
import type { Contact } from "../types";
import { usePagedList, useDebounced } from "../usePagedList";
import { useTitle } from "../useTitle";
import ContactFormModal from "./ContactFormModal";

export default function Contacts() {
  useTitle("Contacts");

  const [searchText, setSearchText] = useState("");
  const [formOpen, setFormOpen] = useState(false);

  const search = useDebounced(searchText.trim());
  const { rows, count, page, loading, error, loadMore, retry, reload } = usePagedList<Contact>("contact/list", {
    search,
    order_by: "name",
  });

  // Try again repeats the same request (same page), so a failed page is never skipped.
  const errorBox = error && (
    <div className="alert alert-danger d-flex align-items-center justify-content-between gap-2" role="alert">
      <span>{error.message}</span>
      <button type="button" className="btn btn-sm btn-primary" onClick={retry}>
        Try again
      </button>
    </div>
  );

  function results() {
    if (loading && rows.length === 0) return <Skeleton lines={6} height={24} />;
    if (error && rows.length === 0) return errorBox;
    if (rows.length === 0) {
      const searching = search !== "";
      return (
        <EmptyState
          icon={Users}
          title={searching ? "No contacts match" : "No contacts yet"}
          hint={searching ? "Try a different search." : "Add recruiters, referrers and hiring managers here."}
        />
      );
    }
    return (
      <div aria-busy={loading} className={loading && page === 1 ? "opacity-50" : ""}>
        {errorBox}
        <div className="dash-card d-none d-lg-block">
          <table className="table mb-0 align-middle">
            <thead>
              <tr>
                <th>Name</th>
                <th>Role</th>
                <th>Company</th>
                <th>Email</th>
                <th>Phone</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((c) => (
                <tr key={c.id}>
                  <td>
                    <Link to={`/contacts/${c.id}`} className="fw-bold">
                      {c.name}
                    </Link>
                  </td>
                  <td>{CONTACT_ROLES[c.role] ?? c.role}</td>
                  <td>{c.company?.name ?? "—"}</td>
                  <td>{c.email || "—"}</td>
                  <td className="num">{c.phone || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="d-lg-none">
          {rows.map((c) => (
            <Link key={c.id} to={`/contacts/${c.id}`} className="dash-card d-block p-3 mb-2 text-reset text-decoration-none">
              <div className="fw-bold">{c.name}</div>
              <div className="text-muted-jt">
                {CONTACT_ROLES[c.role] ?? c.role}
                {c.company ? ` · ${c.company.name}` : ""}
              </div>
              {c.email && <div className="small text-break">{c.email}</div>}
              {c.phone && <div className="small num">{c.phone}</div>}
            </Link>
          ))}
        </div>
        {rows.length < count && !error && (
          <div className="text-center mt-3">
            <button type="button" className="btn btn-outline-secondary" disabled={loading} onClick={loadMore}>
              Load more
            </button>
          </div>
        )}
      </div>
    );
  }

  return (
    <>
      <PageHeader
        title="Contacts"
        actions={
          <button type="button" className="btn btn-primary" onClick={() => setFormOpen(true)}>
            New contact
          </button>
        }
      />
      <div className="mb-3">
        <input
          type="search"
          className="form-control form-control-sm w-auto"
          aria-label="Search contacts"
          placeholder="Search"
          value={searchText}
          onChange={(e) => setSearchText(e.target.value)}
        />
      </div>
      {results()}
      <ContactFormModal
        show={formOpen}
        onSaved={() => {
          setFormOpen(false);
          reload(); // from page 1, so the new contact shows
        }}
        onClose={() => setFormOpen(false)}
      />
    </>
  );
}
