"use client";

import { useCallback, useState } from "react";
import type { ApiResult } from "@/lib/api";
import { ApiError } from "@/lib/api";

export interface SimulationState<T> {
  data: T | null;
  demo: boolean;
  loading: boolean;
  error: string | null;
  ranOnce: boolean;
}

/**
 * Drives a single simulator call: tracks loading/error/demo provenance and
 * exposes a `run` that takes a producer returning an ApiResult. Real HTTP
 * errors (ApiError) become an error message; connection errors are already
 * handled upstream by the api client's demo fallback.
 */
export function useSimulation<T>() {
  const [state, setState] = useState<SimulationState<T>>({
    data: null,
    demo: false,
    loading: false,
    error: null,
    ranOnce: false,
  });

  const run = useCallback(async (producer: () => Promise<ApiResult<T>>) => {
    setState((s) => ({ ...s, loading: true, error: null }));
    try {
      const { data, demo } = await producer();
      setState({ data, demo, loading: false, error: null, ranOnce: true });
    } catch (err) {
      const message =
        err instanceof ApiError
          ? `${err.message} (HTTP ${err.status})`
          : err instanceof Error
            ? err.message
            : "Unknown error";
      setState((s) => ({ ...s, loading: false, error: message, ranOnce: true }));
    }
  }, []);

  const reset = useCallback(() => {
    setState({
      data: null,
      demo: false,
      loading: false,
      error: null,
      ranOnce: false,
    });
  }, []);

  return { ...state, run, reset };
}
