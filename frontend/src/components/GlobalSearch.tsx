import { useEffect, useState, type KeyboardEvent } from "react";
import { Link, useNavigate } from "react-router";
import { Search } from "lucide-react";
import { api } from "../api";
import { SEARCH_DEBOUNCE_MS } from "../constants";
import type { SearchRow } from "../types";

const MIN_LENGTH = 2;

function pathFor(row: SearchRow) {
  return row.type === "application" ? `/applications/${row.id}` : `/contacts/${row.id}`;
}

// Search box with a dropdown of matching applications and contacts.
// `onDone` runs after a result is opened or Esc is pressed (the phone bar uses it to close itself).
export default function GlobalSearch({ autoFocus = false, onDone }: { autoFocus?: boolean; onDone?: () => void }) {
  const navigate = useNavigate();
  const [query, setQuery] = useState("");
  const [rows, setRows] = useState<SearchRow[] | null>(null); // null = nothing to show
  const [active, setActive] = useState(0);

  // Wait until typing pauses, then search. A late answer for an old query is ignored.
  useEffect(() => {
    const text = query.trim();
    if (text.length < MIN_LENGTH) {
      setRows(null);
      return;
    }
    let current = true;
    const timer = setTimeout(() => {
      api
        .post<{ results: SearchRow[] }>("search", { q: text })
        .then((data) => {
          if (!current) return;
          setRows(data.results);
          setActive(0);
        })
        .catch(() => current && setRows([]));
    }, SEARCH_DEBOUNCE_MS);
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [query]);

  function close() {
    setRows(null);
    onDone?.();
  }

  function open(row: SearchRow) {
    setQuery("");
    close();
    navigate(pathFor(row));
  }

  function onKeyDown(event: KeyboardEvent) {
    if (event.key === "Escape") {
      close();
    } else if (rows && rows.length > 0) {
      if (event.key === "ArrowDown") {
        event.preventDefault();
        setActive((active + 1) % rows.length);
      } else if (event.key === "ArrowUp") {
        event.preventDefault();
        setActive((active - 1 + rows.length) % rows.length);
      } else if (event.key === "Enter") {
        event.preventDefault();
        open(rows[active]);
      }
    }
  }

  return (
    <div
      className="global-search"
      onBlur={(event) => {
        // Keep the list open while focus moves to one of its links.
        if (!event.currentTarget.contains(event.relatedTarget)) setRows(null);
      }}
    >
      <Search size={16} className="global-search-icon" aria-hidden="true" />
      <input
        type="search"
        className="form-control"
        placeholder="Search applications and contacts"
        aria-label="Search"
        autoFocus={autoFocus}
        value={query}
        onChange={(e) => {
          setQuery(e.target.value);
          setRows(null); // old results must not be openable while the new search is pending
        }}
        onKeyDown={onKeyDown}
      />
      {rows && (
        // Mousedown is blocked so focus stays in the input: Safari does not focus a tapped link,
        // and the blur handler above would close the list before the click lands.
        <div className="global-search-results list-group" onMouseDown={(e) => e.preventDefault()}>
          {rows.length === 0 && <div className="list-group-item text-muted-jt">No matches</div>}
          {rows.map((row, i) => (
            <Link
              key={row.type + row.id}
              to={pathFor(row)}
              aria-current={i === active}
              className={"list-group-item list-group-item-action" + (i === active ? " active-row" : "")}
              onClick={() => {
                setQuery("");
                close();
              }}
            >
              <div>{row.title}</div>
              <div className="text-muted-jt small">{row.subtitle}</div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
