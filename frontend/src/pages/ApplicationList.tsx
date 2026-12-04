import { useState } from "react";
import { Dropdown } from "react-bootstrap";
import { Link, useOutletContext } from "react-router";
import { Briefcase } from "lucide-react";
import EmptyState from "../components/EmptyState";
import type { LayoutOutletContext } from "../components/Layout";
import PageHeader from "../components/PageHeader";
import Skeleton from "../components/Skeleton";
import StatusTag from "../components/StatusTag";
import { formatDate, formatDateTime } from "../format";
import { PRIORITIES, SOURCES, STATUSES } from "../status";
import type { Application } from "../types";
import { usePagedList, useDebounced } from "../usePagedList";
import { useTitle } from "../useTitle";

const SORTS: Record<string, { label: string; order_by: string; order_type: string }> = {
  updated: { label: "Last updated", order_by: "modified_on", order_type: "desc" },
  company: { label: "Company", order_by: "company", order_type: "asc" },
  date: { label: "Date applied", order_by: "date_applied", order_type: "desc" },
  status: { label: "Status", order_by: "status", order_type: "asc" },
};

type Option = { value: string; label: string };

const toOptions = (map: Record<string, string>): Option[] =>
  Object.entries(map).map(([value, label]) => ({ value, label }));

// A dropdown of checkboxes; `selected` is the list of ticked values.
function MultiFilter(props: {
  label: string;
  options: Option[];
  selected: string[];
  onChange: (values: string[]) => void;
}) {
  const { label, options, selected, onChange } = props;

  function toggle(value: string) {
    onChange(selected.includes(value) ? selected.filter((v) => v !== value) : [...selected, value]);
  }

  return (
    <Dropdown autoClose="outside">
      <Dropdown.Toggle variant="outline-secondary" size="sm">
        {label}
        {selected.length > 0 ? ` (${selected.length})` : ""}
      </Dropdown.Toggle>
      <Dropdown.Menu className="px-3 py-2">
        {options.map((o) => (
          <div className="form-check" key={o.value}>
            <input
              id={`${label}-${o.value}`}
              className="form-check-input"
              type="checkbox"
              checked={selected.includes(o.value)}
              onChange={() => toggle(o.value)}
            />
            <label className="form-check-label" htmlFor={`${label}-${o.value}`}>
              {o.label}
            </label>
          </div>
        ))}
      </Dropdown.Menu>
    </Dropdown>
  );
}

export default function ApplicationList() {
  useTitle("Applications");
  const outlet = useOutletContext<LayoutOutletContext | null>();

  const [searchText, setSearchText] = useState("");
  const [status, setStatus] = useState<string[]>([]);
  const [source, setSource] = useState<string[]>([]);
  const [priority, setPriority] = useState<string[]>([]);
  const [sort, setSort] = useState("updated");

  const search = useDebounced(searchText.trim());
  const { rows, count, page, loading, error, loadMore, retry } = usePagedList<Application>("application/list", {
    search,
    status,
    source,
    priority,
    order_by: SORTS[sort].order_by,
    order_type: SORTS[sort].order_type,
  });

  const filtered = search !== "" || status.length > 0 || source.length > 0 || priority.length > 0;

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
      return (
        <EmptyState
          icon={Briefcase}
          title={filtered ? "No applications match" : "No applications yet"}
          hint={filtered ? "Try changing the search or filters." : "Add your first application to get started."}
          action={
            filtered ? undefined : (
              <button type="button" className="btn btn-primary" onClick={() => outlet?.openQuickAdd()}>
                Quick add
              </button>
            )
          }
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
                <th>Company</th>
                <th>Role</th>
                <th>Status</th>
                <th>Source</th>
                <th>Date applied</th>
                <th>Priority</th>
                <th>Updated</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((a) => (
                <tr key={a.id}>
                  <td>
                    <Link to={`/applications/${a.id}`} className="fw-bold">
                      {a.company.name}
                    </Link>
                  </td>
                  <td>{a.role_title}</td>
                  <td>
                    <StatusTag status={a.status} label={a.status_label} />
                  </td>
                  <td>{SOURCES[a.source] ?? a.source}</td>
                  <td className="num">{a.date_applied ? formatDate(a.date_applied) : "—"}</td>
                  <td>{PRIORITIES[a.priority] ?? a.priority}</td>
                  <td className="num">{formatDateTime(a.modified_on)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="d-lg-none">
          {rows.map((a) => (
            <Link
              key={a.id}
              to={`/applications/${a.id}`}
              className="dash-card d-block p-3 mb-2 text-reset text-decoration-none"
            >
              <div className="fw-bold">{a.company.name}</div>
              <div className="text-muted-jt mb-1">{a.role_title}</div>
              <div className="d-flex align-items-center gap-2">
                <StatusTag status={a.status} label={a.status_label} />
                <span className="text-muted-jt small num">{a.date_applied ? formatDate(a.date_applied) : "—"}</span>
              </div>
            </Link>
          ))}
        </div>
        {rows.length < count && !error && (
          <div className="text-center mt-3">
            <button
              type="button"
              className="btn btn-outline-secondary"
              disabled={loading}
              onClick={loadMore}
            >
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
        title="Applications"
        actions={
          <Link to="/applications/new" className="btn btn-primary">
            New application
          </Link>
        }
      />
      <div className="d-flex flex-wrap align-items-center gap-2 mb-3">
        <input
          type="search"
          className="form-control form-control-sm w-auto"
          aria-label="Search applications"
          placeholder="Search"
          value={searchText}
          onChange={(e) => setSearchText(e.target.value)}
        />
        <MultiFilter label="Status" options={STATUSES} selected={status} onChange={setStatus} />
        <MultiFilter label="Source" options={toOptions(SOURCES)} selected={source} onChange={setSource} />
        <MultiFilter label="Priority" options={toOptions(PRIORITIES)} selected={priority} onChange={setPriority} />
        <select
          className="form-select form-select-sm w-auto"
          aria-label="Sort by"
          value={sort}
          onChange={(e) => setSort(e.target.value)}
        >
          {Object.entries(SORTS).map(([value, s]) => (
            <option key={value} value={value}>
              {s.label}
            </option>
          ))}
        </select>
      </div>
      {results()}
    </>
  );
}
