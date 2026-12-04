import { useCallback, useEffect, useState } from "react";
import { api, ApiError } from "./api";
import { GENERIC_ERROR, LIST_PAGE_SIZE, LIST_SEARCH_DEBOUNCE_MS } from "./constants";
import type { Page } from "./types";

// Returns `value` after it has stopped changing for a short while (used for search boxes).
export function useDebounced<T>(value: T): T {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), LIST_SEARCH_DEBOUNCE_MS);
    return () => clearTimeout(timer);
  }, [value]);
  return debounced;
}

// Loads a "Load more" list from POST `path`. `body` holds the filters (no page numbers).
// When the filters change it goes back to page 1; page 1 replaces the rows, later pages are added.
// A failed page never moves on: `retry()` asks for the same page again.
export function usePagedList<T>(path: string, body: object) {
  const key = JSON.stringify(body);
  const [paging, setPaging] = useState({ key, page: 1 });
  // The page belongs to one set of filters. Any change of filters (even back to an earlier one) starts at page 1.
  if (paging.key !== key) setPaging({ key, page: 1 });
  const page = paging.key === key ? paging.page : 1;

  const [rows, setRows] = useState<T[]>([]);
  const [count, setCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<ApiError | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let current = true; // turns false when the inputs change, so a late answer is ignored
    setLoading(true);
    api
      .post<Page<T>>(path, { ...body, page, page_size: LIST_PAGE_SIZE })
      .then((result) => {
        if (!current) return;
        setRows((old) => (page === 1 ? result.results : [...old, ...result.results]));
        setCount(result.count);
        setError(null);
        setLoading(false);
      })
      .catch((e) => {
        if (!current) return;
        setError(e instanceof ApiError ? e : new ApiError(0, GENERIC_ERROR));
        // Never keep rows that belong to older filters. A failed later page keeps the rows already loaded.
        if (page === 1) {
          setRows([]);
          setCount(0);
        }
        setLoading(false);
      });
    return () => {
      current = false;
    };
  }, [path, key, page, attempt]);

  const loadMore = useCallback(() => setPaging({ key, page: page + 1 }), [key, page]);
  const retry = useCallback(() => setAttempt((n) => n + 1), []);
  // Back to page 1 (for example after adding a row).
  const reload = useCallback(() => {
    setPaging({ key, page: 1 });
    setAttempt((n) => n + 1);
  }, [key]);

  return { rows, count, page, loading, error, loadMore, retry, reload };
}
