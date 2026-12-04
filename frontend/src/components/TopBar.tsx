import { Plus } from "lucide-react";
import GlobalSearch from "./GlobalSearch";

// Desktop top bar: search on the left, "+ New" on the right.
export default function TopBar({ onNew }: { onNew: () => void }) {
  return (
    <header className="topbar">
      <div className="topbar-search">
        <GlobalSearch />
      </div>
      <button type="button" className="btn btn-primary d-flex align-items-center gap-1" onClick={onNew}>
        <Plus size={16} aria-hidden="true" /> New
      </button>
    </header>
  );
}
