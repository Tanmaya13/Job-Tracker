import { useCallback, useEffect, useState } from "react";
import { ApiError } from "./api";
import { GENERIC_ERROR } from "./constants";

// Runs `load` on mount and whenever `deps` change. `reload()` runs it again.
export function useLoad<T>(load: () => Promise<T>, deps: unknown[]) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [loading, setLoading] = useState(true);
  const [counter, setCounter] = useState(0);

  useEffect(() => {
    let current = true; // turns false when deps change, so a late answer is ignored
    setLoading(true);
    load()
      .then((result) => {
        if (!current) return;
        setData(result);
        setError(null);
        setLoading(false);
      })
      .catch((e) => {
        if (!current) return;
        setError(e instanceof ApiError ? e : new ApiError(0, GENERIC_ERROR));
        setLoading(false);
      });
    return () => {
      current = false;
    };
  }, [...deps, counter]);

  const reload = useCallback(() => setCounter((n) => n + 1), []);
  return { data, error, loading, reload };
}
