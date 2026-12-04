import { useEffect, useState } from "react";
import { Link, useOutletContext } from "react-router";
import {
  DndContext,
  DragOverlay,
  MouseSensor,
  TouchSensor,
  useDraggable,
  useDroppable,
  useSensor,
  useSensors,
  type DragEndEvent,
} from "@dnd-kit/core";
import { Kanban } from "lucide-react";
import { api, errorMessage } from "../api";
import EmptyState from "../components/EmptyState";
import PageHeader from "../components/PageHeader";
import Skeleton from "../components/Skeleton";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import type { LayoutOutletContext } from "../components/Layout";
import { offerFollowUp } from "../followUp";
import { PRIORITIES, SOURCES } from "../status";
import { useLoad } from "../useLoad";
import { useTitle } from "../useTitle";
import type { Board, BoardCard, StatusChanged } from "../types";

type Column = Board["columns"][number];
type MoveFn = (cardId: number, toStatus: string) => void;

// Returns the columns with one card taken out of `from` and put at the top of `to`.
function moveInColumns(columns: Column[], card: BoardCard, from: string, to: string): Column[] {
  return columns.map((c) => {
    if (c.status === from) return { ...c, applications: c.applications.filter((a) => a.id !== card.id) };
    if (c.status === to) return { ...c, applications: [card, ...c.applications] };
    return c;
  });
}

function daysText(days: number) {
  return days === 1 ? "1 day" : `${days} days`;
}

// One application card. The whole card can be dragged; the select moves it without dragging.
function Card({ card, columns, onMove }: { card: BoardCard; columns: Column[]; onMove: MoveFn }) {
  const { setNodeRef, listeners, isDragging } = useDraggable({ id: card.id });
  const current = columns.find((c) => c.applications.some((a) => a.id === card.id));

  return (
    <div ref={setNodeRef} {...listeners} className={`board-card${isDragging ? " is-dragging" : ""}`}>
      <Link to={`/applications/${card.id}`} draggable={false}>
        <div className="fw-bold">{card.company_name}</div>
        <div className="text-muted-jt">{card.role_title}</div>
        <div className="d-flex align-items-center gap-2 mt-1 small text-muted-jt">
          {card.priority === "high" && (
            <span className="dash-tag" style={{ background: "#FDECEC", color: "#BA1A1A" }}>
              HIGH
            </span>
          )}
          <span>
            {SOURCES[card.source] ?? card.source} · {daysText(card.days_in_stage)}
          </span>
        </div>
      </Link>
      <select
        className="form-select form-select-sm mt-2"
        aria-label={`Move ${card.company_name} to another stage`}
        value=""
        onChange={(e) => onMove(card.id, e.target.value)}
      >
        <option value="">Move to…</option>
        {columns
          .filter((c) => c.status !== current?.status)
          .map((c) => (
            <option key={c.status} value={c.status}>
              {c.label}
            </option>
          ))}
      </select>
    </div>
  );
}

// A column cards can be dropped on. On a phone only the selected column shows.
function ColumnView(props: { column: Column; columns: Column[]; visibleOnPhone: boolean; onMove: MoveFn }) {
  const { column, columns, visibleOnPhone, onMove } = props;
  const { setNodeRef, isOver } = useDroppable({ id: column.status });
  const hide = visibleOnPhone ? "" : " d-none d-lg-block";

  return (
    <section ref={setNodeRef} aria-label={column.label} className={`board-col${isOver ? " is-over" : ""}${hide}`}>
      <div className="board-colh">
        {column.label}
        <span className="text-muted-jt fw-medium">{column.applications.length}</span>
      </div>
      {column.applications.map((card) => (
        <Card key={card.id} card={card} columns={columns} onMove={onMove} />
      ))}
    </section>
  );
}

// A phone pill that selects a column; a card can also be dropped on it.
function Pill({ column, on, onSelect }: { column: Column; on: boolean; onSelect: () => void }) {
  const { setNodeRef, isOver } = useDroppable({ id: `pill-${column.status}` });
  return (
    <button
      ref={setNodeRef}
      type="button"
      className={`${on ? "on" : ""}${isOver ? " is-over" : ""}`}
      aria-pressed={on}
      onClick={onSelect}
    >
      {column.label} {column.applications.length}
    </button>
  );
}

export default function BoardPage() {
  useTitle("Board");
  const { refreshMe } = useAuth();
  const { showToast } = useToast();
  const outlet = useOutletContext<LayoutOutletContext | null>();

  const [source, setSource] = useState("");
  const [priority, setPriority] = useState("");
  const [showClosed, setShowClosed] = useState(false);
  const [selected, setSelected] = useState(""); // phone column; "" = pick a default
  const [columns, setColumns] = useState<Column[] | null>(null); // null until the first load
  const [dragging, setDragging] = useState<BoardCard | null>(null);

  const { data, error, loading, reload } = useLoad(() => {
    const params = new URLSearchParams();
    if (source) params.set("source", source);
    if (priority) params.set("priority", priority);
    if (showClosed) params.set("show_closed", "1");
    const query = params.toString();
    return api.get<Board>(query ? `board?${query}` : "board");
  }, [source, priority, showClosed]);

  // The cards live in local state so a move shows at once.
  useEffect(() => {
    if (data) setColumns(data.columns);
  }, [data]);

  const sensors = useSensors(
    useSensor(MouseSensor, { activationConstraint: { distance: 5 } }),
    useSensor(TouchSensor, { activationConstraint: { delay: 250, tolerance: 5 } }),
  );

  // Used by both drag and drop and the "Move to…" menu.
  async function moveCard(cardId: number, toStatus: string) {
    const from = columns?.find((c) => c.applications.some((a) => a.id === cardId));
    const card = from?.applications.find((a) => a.id === cardId);
    if (!from || !card || !toStatus || from.status === toStatus) return;

    // Functional updates, so two moves in flight don't undo each other.
    setColumns((cur) => cur && moveInColumns(cur, { ...card, days_in_stage: 0 }, from.status, toStatus));
    try {
      const result = await api.post<StatusChanged>(`application/${cardId}/status`, { status: toStatus });
      if (result.follow_up) {
        offerFollowUp(
          showToast,
          { applicationId: cardId, title: result.follow_up.title, dueAt: result.follow_up.due_at },
          refreshMe,
        );
      }
    } catch (e) {
      setColumns((cur) => cur && moveInColumns(cur, card, toStatus, from.status));
      showToast(errorMessage(e),{ kind: "error" });
    }
  }

  function onDragEnd(event: DragEndEvent) {
    setDragging(null);
    if (!event.over) return;
    moveCard(Number(event.active.id), String(event.over.id).replace("pill-", ""));
  }

  if (loading && !data) return <Skeleton lines={6} height={24} />;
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

  if (!columns) return <Skeleton lines={6} height={24} />;

  const isEmpty = columns.every((c) => c.applications.length === 0);
  // Phone default: the first column with cards, otherwise Applied.
  const defaultStatus = columns.find((c) => c.applications.length > 0)?.status || "applied";
  // A chosen column can vanish (Show closed turned off), so check it still exists.
  const phoneStatus = columns.some((c) => c.status === selected) ? selected : defaultStatus;
  const filtered = source !== "" || priority !== "";

  return (
    <>
      <PageHeader title="Board" />
      <div className="d-flex flex-wrap align-items-center gap-2 mb-3">
        <label className="d-flex align-items-center gap-1">
          <span className="text-muted-jt">Source</span>
          <select className="form-select form-select-sm" value={source} onChange={(e) => setSource(e.target.value)}>
            <option value="">All</option>
            {Object.entries(SOURCES).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <label className="d-flex align-items-center gap-1">
          <span className="text-muted-jt">Priority</span>
          <select className="form-select form-select-sm" value={priority} onChange={(e) => setPriority(e.target.value)}>
            <option value="">All</option>
            {Object.entries(PRIORITIES).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <div className="form-check form-switch mb-0">
          <input
            id="board-closed"
            className="form-check-input"
            type="checkbox"
            role="switch"
            checked={showClosed}
            onChange={(e) => setShowClosed(e.target.checked)}
          />
          <label className="form-check-label" htmlFor="board-closed">
            Show closed
          </label>
        </div>
      </div>
      {isEmpty && (
        <EmptyState
          icon={Kanban}
          title={filtered ? "No applications match these filters" : "No applications yet"}
          hint={filtered ? undefined : "Add your first application to start the board."}
          action={
            filtered ? undefined : (
              <button type="button" className="btn btn-primary" onClick={() => outlet?.openQuickAdd()}>
                Quick add
              </button>
            )
          }
        />
      )}
      <DndContext
        sensors={sensors}
        onDragStart={(e) =>
          setDragging(columns.flatMap((c) => c.applications).find((a) => a.id === Number(e.active.id)) ?? null)
        }
        onDragEnd={onDragEnd}
        onDragCancel={() => setDragging(null)}
      >
        <div className={isEmpty ? "d-none d-lg-block" : ""}>
          <div className="board-pills d-lg-none">
            {columns.map((c) => (
              <Pill key={c.status} column={c} on={c.status === phoneStatus} onSelect={() => setSelected(c.status)} />
            ))}
          </div>
          <div className="board-cols">
            {columns.map((c) => (
              <ColumnView
                key={c.status}
                column={c}
                columns={columns}
                visibleOnPhone={c.status === phoneStatus}
                onMove={moveCard}
              />
            ))}
          </div>
          <p className="text-muted-jt small d-lg-none">Long-press a card to move it, or use Move to…</p>
        </div>
        <DragOverlay>
          {dragging && (
            <div className="board-card">
              <div className="fw-bold">{dragging.company_name}</div>
              <div className="text-muted-jt">{dragging.role_title}</div>
            </div>
          )}
        </DragOverlay>
      </DndContext>
    </>
  );
}
