import type { CSSProperties, ReactNode } from "react";
import { Link } from "react-router";
import { BadgeIndianRupee } from "lucide-react";
import { api } from "../api";
import EmptyState from "../components/EmptyState";
import PageHeader from "../components/PageHeader";
import Skeleton from "../components/Skeleton";
import { formatDate, formatLakhs } from "../format";
import { BUYOUTS } from "../status";
import type { OfferCompareRow } from "../types";
import { useLoad } from "../useLoad";
import { useTitle } from "../useTitle";

// Decision deadline: red and bold when it is soon, grey when it has passed.
function deadlineStyle(state: OfferCompareRow["deadline_state"]): CSSProperties {
  if (state === "soon") return { color: "#BA1A1A", fontWeight: 700 };
  if (state === "past") return { color: "#6B7280" };
  return {};
}

const ROWS: { label: string; cell: (o: OfferCompareRow) => ReactNode }[] = [
  { label: "Fixed", cell: (o) => formatLakhs(o.fixed_ctc) },
  { label: "Variable", cell: (o) => formatLakhs(o.variable) },
  { label: "Joining bonus", cell: (o) => formatLakhs(o.joining_bonus) },
  {
    label: "Total",
    cell: (o) => (
      <>
        {/* The API sends "0.00" when no amount is filled in; that is not a real total. */}
        <strong>{o.fixed_ctc || o.variable || o.joining_bonus ? formatLakhs(o.total_ctc) : "—"}</strong>
        {o.is_best && <span className="badge ms-2" style={{ background: "#2E7D4F", color: "#fff" }}>Best</span>}
      </>
    ),
  },
  { label: "ESOPs & other", cell: (o) => o.esops_other || "—" },
  { label: "Buyout", cell: (o) => BUYOUTS[o.buyout] ?? "—" },
  { label: "Joining date", cell: (o) => (o.joining_date ? formatDate(o.joining_date) : "—") },
  { label: "Location", cell: (o) => o.location || "—" },
  {
    label: "Decision deadline",
    cell: (o) =>
      o.decision_deadline ? <span style={deadlineStyle(o.deadline_state)}>{formatDate(o.decision_deadline)}</span> : "—",
  },
  { label: "Benefits", cell: (o) => o.benefits_notes || "—" },
];

export default function Offers() {
  useTitle("Offers");
  const { data, error, reload } = useLoad(() => api.get<{ results: OfferCompareRow[] }>("offer/compare"), []);

  function content() {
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
    if (!data) return <Skeleton lines={8} height={24} />;
    if (data.results.length === 0) {
      return <EmptyState icon={BadgeIndianRupee} title="No offers yet. Add one from an application's page." />;
    }
    return (
      <div className="dash-card offers-scroll">
        <table className="table mb-0 offers-table">
          <thead>
            <tr>
              <th scope="col">Company / role</th>
              {data.results.map((o) => (
                <th scope="col" key={o.id}>
                  <Link to={`/applications/${o.application_id}`}>
                    {o.company_name} · {o.role_title}
                  </Link>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {ROWS.map((r) => (
              <tr key={r.label}>
                <th scope="row">{r.label}</th>
                {data.results.map((o) => (
                  <td key={o.id} className="num">
                    {r.cell(o)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  }

  return (
    <>
      <PageHeader title="Offers" />
      {content()}
    </>
  );
}
