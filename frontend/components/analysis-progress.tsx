"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import {
  analysisJobSchema,
  apiUrl,
  getAnalysisJob,
  retryAnalysisJob,
  type AnalysisJob,
} from "@/lib/api/analysis-jobs";

export function AnalysisProgress({ initialJob }: { initialJob: AnalysisJob }) {
  const router = useRouter();
  const [job, setJob] = useState(initialJob);

  useEffect(() => {
    if (["completed", "failed", "cancelled"].includes(job.status)) return;

    let polling: ReturnType<typeof setInterval> | undefined;
    const events = new EventSource(
      apiUrl(`/api/v1/analysis-jobs/${job.id}/events`),
    );
    const update = (next: AnalysisJob) => {
      setJob(next);
      if (next.status === "completed") router.refresh();
    };
    events.addEventListener("progress", (event) => {
      const parsed = analysisJobSchema.safeParse(
        JSON.parse((event as MessageEvent).data),
      );
      if (parsed.success) update(parsed.data);
    });
    events.onerror = () => {
      events.close();
      polling = setInterval(() => {
        void getAnalysisJob(job.id).then(update);
      }, 1500);
    };
    return () => {
      events.close();
      if (polling) clearInterval(polling);
    };
  }, [job.id, job.status, router]);

  const failed = job.status === "failed";

  async function retry() {
    const next = await retryAnalysisJob(job.id);
    setJob(next);
  }
  return (
    <main className="analysis-job-page grid-surface">
      <section className="analysis-job-card" aria-live="polite">
        <span className="workspace-kicker">Repository investigation</span>
        <h1>{failed ? "Analysis needs attention." : job.stage}</h1>
        <p>
          {failed
            ? (job.error_message ??
              "The worker could not finish this analysis.")
            : "You can refresh or leave this page. The worker and its progress are persisted independently."}
        </p>
        <div
          className="analysis-job-track"
          role="progressbar"
          aria-label="Repository analysis progress"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={job.progress}
        >
          <i style={{ width: `${job.progress}%` }} />
        </div>
        <footer>
          <span>{job.status.replaceAll("_", " ")}</span>
          <strong>{job.progress}%</strong>
        </footer>
        {failed ? (
          <button
            className="analysis-job-retry"
            type="button"
            onClick={() => void retry()}
          >
            Retry analysis →
          </button>
        ) : null}
      </section>
    </main>
  );
}
