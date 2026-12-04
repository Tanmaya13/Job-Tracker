import type { ReactNode } from "react";
import { Link } from "react-router";
import {
  ArcElement,
  BarController,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  DoughnutController,
  Legend,
  LineController,
  LineElement,
  LinearScale,
  PointElement,
  Tooltip,
} from "chart.js";
import type { ChartData, ChartOptions } from "chart.js";
import { Bar, Chart, Doughnut } from "react-chartjs-2";
import Skeleton from "../components/Skeleton";
import { api } from "../api";
import { formatDate, formatPercent } from "../format";
import { useLoad } from "../useLoad";
import { useTitle } from "../useTitle";
import type { Dashboard } from "../types";

// Register only what the charts below use.
ChartJS.register(
  BarController, BarElement, LineController, LineElement, PointElement,
  ArcElement, DoughnutController, CategoryScale, LinearScale, Tooltip, Legend,
);
ChartJS.defaults.font.family = "'Inter Variable', Inter, system-ui, sans-serif";

const PRIMARY = "#3559A8";
const PRIMARY_FADED = "rgba(53, 89, 168, 0.35)";
const TERTIARY = "#705574";
const GRID = "#E5E7EB";

// Doughnut colours come from the status palette: blue = applied, mauve = technical,
// green = accepted, red = rejected, greys = withdrawn / ghosted.
const BREAKDOWN_COLORS: Record<string, string> = {
  in_progress: PRIMARY,
  interviewing: TERTIARY,
  accepted: "#2E7D4F",
  rejected: "#BA1A1A",
  withdrawn: "#9CA3AF",
  ghosted: "#C9CCD3",
};

// Tag colours for the Today table, by kind.
const TAG_COLORS = {
  overdue: { bg: "#FDECEC", fg: "#BA1A1A" },
  reminder: { bg: "#EEF2FB", fg: "#3559A8" },
  interview: { bg: "#F6EEF7", fg: "#705574" },
  quiet: { bg: "#F3F4F6", fg: "#4B5160" },
};

// Options shared by the bar charts. `afterLabel` adds a line to the tooltip.
function barOptions(horizontal: boolean, legend: boolean, afterLabel?: (i: number) => string): ChartOptions<"bar"> {
  return {
    indexAxis: horizontal ? "y" : "x",
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: { display: legend },
      tooltip: afterLabel ? { callbacks: { afterLabel: (item) => afterLabel(item.dataIndex) } } : {},
    },
    scales: {
      x: { grid: { color: GRID }, beginAtZero: true, ticks: { precision: 0 } },
      y: { grid: { color: GRID }, beginAtZero: true, ticks: { precision: 0 } },
    },
  };
}

function ChartCard({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="dash-card">
      <div className="dash-ch">{title}</div>
      <div className="dash-chart">{children}</div>
    </div>
  );
}

function Cell({ label, children, extra }: { label: string; children: ReactNode; extra?: ReactNode }) {
  return (
    <div className="dash-st">
      <div className="dash-lbl">{label}</div>
      <div className="dash-val num">{children}</div>
      {extra}
    </div>
  );
}

function Strip({ d }: { d: Dashboard }) {
  const { countdown: c, kpis: k } = d;
  const delta = k.response_rate_delta;
  return (
    <div className="dash-strip">
      <Cell label="Days since hunt">{c.days_since_hunt ?? "—"}</Cell>
      <Cell
        label="Last working day"
        extra={c.notice_state === "not_resigned" && <div className="dash-sub">Not resigned yet</div>}
      >
        {c.last_working_day ? formatDate(c.last_working_day) : "—"}
      </Cell>
      <Cell
        label="Notice remaining"
        extra={
          <>
            <div className="dash-bar" aria-hidden="true">
              <div style={{ width: `${c.progress_pct}%` }} />
            </div>
            {c.working_days_remaining !== null && <div className="dash-sub">{c.working_days_remaining} working days</div>}
            {c.notice_state === "served" && <div className="dash-sub">Notice served</div>}
          </>
        }
      >
        {c.days_remaining ?? "—"}
        {c.days_remaining !== null && c.total_days !== null && <span className="dash-sub">/{c.total_days} d</span>}
      </Cell>
      <Cell label="Active">
        {k.active}
        <span className="dash-chip dash-chip-up">+{k.applied_this_week}</span>
      </Cell>
      <Cell label="Interviews this week" extra={<div className="dash-sub">last week {k.interviews_last_week}</div>}>
        {k.interviews_this_week}
      </Cell>
      <Cell label="Response rate">
        {formatPercent(k.response_rate)}
        {delta !== null && (
          <span
            className="dash-chip"
            style={delta >= 0 ? { background: "#E3F5EA", color: "#2E7D4F" } : { background: "#FDECEC", color: "#BA1A1A" }}
          >
            {delta >= 0 ? "+" : "-"}
            {Math.abs(delta)} pts
          </span>
        )}
      </Cell>
      <Cell
        label="Offers"
        extra={k.next_decision_days !== null && <div className="dash-sub">decision in {k.next_decision_days} d</div>}
      >
        {k.offers}
      </Cell>
    </div>
  );
}

function Charts({ d }: { d: Dashboard }) {
  const { weekly, callback, breakdown } = d.charts;
  const weeklyData: ChartData<"bar" | "line"> = {
    labels: weekly.map((w) => formatDate(w.week_start).replace(/ \d{4}$/, "")),
    datasets: [
      {
        type: "bar" as const,
        label: "Applied",
        data: weekly.map((w) => w.applied),
        // the latest week is solid, the rest faded
        backgroundColor: weekly.map((_, i) => (i === weekly.length - 1 ? PRIMARY : PRIMARY_FADED)),
      },
      {
        type: "line" as const,
        label: "Responses",
        data: weekly.map((w) => w.responses),
        borderColor: TERTIARY,
        backgroundColor: TERTIARY,
        tension: 0.3,
      },
    ],
  };
  const funnelData = {
    labels: d.funnel.map((f) => f.label),
    datasets: [{ label: "Applications", data: d.funnel.map((f) => f.count), backgroundColor: PRIMARY }],
  };
  const callbackData = {
    labels: callback.map((c) => c.label),
    datasets: [{ label: "Callback rate (%)", data: callback.map((c) => Math.round(c.rate ?? 0)), backgroundColor: TERTIARY }],
  };
  const breakdownData = {
    labels: breakdown.map((b) => b.label),
    datasets: [
      { data: breakdown.map((b) => b.count), backgroundColor: breakdown.map((b) => BREAKDOWN_COLORS[b.key] ?? "#C9CCD3") },
    ],
  };
  const funnelTip = (i: number) => `avg ${d.funnel[i].avg_days ?? "—"} days in stage`;
  const callbackTip = (i: number) => (callback[i].rate === null ? "no applications" : `${callback[i].applied} applied`);
  const callbackOptions = barOptions(true, false, callbackTip);
  callbackOptions.scales!.x!.ticks = { callback: (v) => `${v}%` };
  callbackOptions.plugins!.tooltip!.callbacks!.label = (item) => `${item.parsed.x}%`;

  return (
    <div className="dash-two">
      <ChartCard title="Applications per week">
        <Chart id="weekly" type="bar" data={weeklyData as ChartData<"bar">} options={barOptions(false, true)} />
      </ChartCard>
      <ChartCard title="Pipeline funnel">
        <Bar id="funnel" data={funnelData} options={barOptions(true, false, funnelTip)} />
      </ChartCard>
      <ChartCard title="Callback rate by source">
        <Bar id="callback" data={callbackData} options={callbackOptions} />
      </ChartCard>
      <ChartCard title="Where things stand">
        <Doughnut
          id="breakdown"
          data={breakdownData}
          options={{ responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "right" } } }}
        />
      </ChartCard>
    </div>
  );
}

function TodayTable({ items }: { items: Dashboard["today"] }) {
  return (
    <div className="dash-card">
      <div className="dash-ch">Today</div>
      {items.length === 0 ? (
        <p className="text-muted-jt m-0 p-3">Nothing needs you today.</p>
      ) : (
        <table className="dash-table">
          <tbody>
            {items.map((item, i) => {
              const tag = TAG_COLORS[item.kind];
              const label = item.kind === "quiet" ? "Nudge" : item.when_label.charAt(0).toUpperCase() + item.when_label.slice(1);
              return (
                <tr key={i}>
                  <td>{item.application_id ? <Link to={`/applications/${item.application_id}`}>{item.title}</Link> : item.title}</td>
                  <td className="text-end">
                    <span className="dash-tag" style={{ background: tag.bg, color: tag.fg }}>
                      {label}
                    </span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
    </div>
  );
}

export default function DashboardPage() {
  useTitle("Dashboard");
  const { data, error, loading, reload } = useLoad(() => api.get<Dashboard>("dashboard"), []);

  if (loading && !data) return <Skeleton lines={6} height={24} />;
  if (error || !data) {
    return (
      <div className="dash-card p-4 text-center">
        <p className="mb-2">{error?.message ?? "Could not load the dashboard."}</p>
        <button type="button" className="btn btn-primary" onClick={reload}>
          Try again
        </button>
      </div>
    );
  }

  return (
    <>
      <h1 className="h4 mb-0">{data.greeting}</h1>
      <p className="text-muted-jt mb-3">
        {data.today_label} · {data.follow_ups_due} {data.follow_ups_due === 1 ? "follow-up" : "follow-ups"} due
      </p>
      <Strip d={data} />
      <Charts d={data} />
      <TodayTable items={data.today} />
    </>
  );
}
