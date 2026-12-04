import { useState } from "react";
import { Pencil } from "lucide-react";
import { api, errorMessage } from "../../api";
import { useToast } from "../../context/ToastContext";
import { formatDateTime, toDateTimeInput } from "../../format";
import { STATUSES } from "../../status";
import type { ApplicationDetail, StatusChange } from "../../types";

const label = (status: string) => STATUSES.find((s) => s.value === status)?.label ?? (status || "Start");

// One timeline row. The pencil swaps the date for an input so a wrong date can be corrected.
function Entry({ entry, onChanged }: { entry: StatusChange; onChanged: () => void }) {
  const { showToast } = useToast();
  const [editing, setEditing] = useState(false);
  const [value, setValue] = useState("");
  const [saving, setSaving] = useState(false);

  function startEditing() {
    setValue(toDateTimeInput(entry.changed_at));
    setEditing(true);
  }

  async function save() {
    setSaving(true);
    try {
      await api.put(`status-change/${entry.id}`, { changed_at: value }); // sent as typed; the server reads it as IST
      setEditing(false);
      onChanged();
    } catch (e) {
      showToast(errorMessage(e),{ kind: "error" });
    }
    setSaving(false);
  }

  return (
    <li className="mb-2">
      <div>{`${label(entry.from_status)} → ${label(entry.to_status)}`}</div>
      {editing ? (
        <div className="d-flex gap-2 align-items-center flex-wrap">
          <label htmlFor={`changed-at-${entry.id}`} className="visually-hidden">
            Changed at
          </label>
          <input
            id={`changed-at-${entry.id}`}
            type="datetime-local"
            className="form-control form-control-sm w-auto"
            value={value}
            onChange={(e) => setValue(e.target.value)}
          />
          <button type="button" className="btn btn-sm btn-primary" disabled={saving || !value} onClick={save}>
            Save date
          </button>
          <button type="button" className="btn btn-sm btn-outline-secondary" onClick={() => setEditing(false)}>
            Cancel
          </button>
        </div>
      ) : (
        <div className="text-muted-jt">
          <span>{formatDateTime(entry.changed_at)}</span>
          <button type="button" className="btn btn-sm btn-link py-0" aria-label="Correct date" onClick={startEditing}>
            <Pencil size={14} aria-hidden="true" />
          </button>
        </div>
      )}
    </li>
  );
}

export default function TimelineCard({ application, onChanged }: { application: ApplicationDetail; onChanged: () => void }) {
  return (
    <section className="dash-card p-3 mb-3">
      <h2 className="h6">Timeline</h2>
      {application.timeline.length === 0 && <p className="text-muted-jt mb-0">No status changes yet.</p>}
      <ul className="list-unstyled mb-0">
        {application.timeline.map((entry) => (
          <Entry key={entry.id} entry={entry} onChanged={onChanged} />
        ))}
      </ul>
    </section>
  );
}
