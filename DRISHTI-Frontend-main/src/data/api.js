import { useEffect, useState } from "react";

export async function fetchJson(path, signal) {
  const response = await fetch(path, { signal });

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(typeof body?.detail === "string" ? body.detail : `HTTP ${response.status}`);
  }

  return response.json();
}

export function useApiQuery(path) {
  const [result, setResult] = useState(null);

  useEffect(() => {
    const controller = new AbortController();

    fetchJson(path, controller.signal).then(
      (data) => {
        if (!controller.signal.aborted) setResult({ path, data, error: "" });
      },
      (error) => {
        if (!controller.signal.aborted) setResult({ path, data: null, error: error.message });
      }
    );

    return () => controller.abort();
  }, [path]);

  if (result?.path !== path) {
    return { data: null, error: "", loading: true };
  }

  return { data: result.data, error: result.error, loading: false };
}
