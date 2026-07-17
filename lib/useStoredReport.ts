"use client";

import { useMemo, useSyncExternalStore } from "react";
import type { RepoReport } from "@/app/components/Dashboard";

const REPORT_KEY = "repoIntelReport";

function subscribe(onStoreChange: () => void) {
  window.addEventListener("storage", onStoreChange);
  return () => window.removeEventListener("storage", onStoreChange);
}

function getSnapshot() {
  return window.localStorage.getItem(REPORT_KEY);
}

function getServerSnapshot() {
  return undefined;
}

export function useStoredReport() {
  const storedReport = useSyncExternalStore(
    subscribe,
    getSnapshot,
    getServerSnapshot,
  );

  const report = useMemo<RepoReport | null>(() => {
    if (!storedReport) return null;
    try {
      return JSON.parse(storedReport) as RepoReport;
    } catch {
      return null;
    }
  }, [storedReport]);

  return {
    report,
    loading: storedReport === undefined,
  };
}
