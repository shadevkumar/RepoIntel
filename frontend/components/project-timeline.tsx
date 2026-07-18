"use client";

import { useEffect, useMemo, useState } from "react";
import { GitCompareArrows, RefreshCw } from "lucide-react";
import { useRouter } from "next/navigation";

import {
  getAnalysisJob,
  getLatestProjectChanges,
  getProjectTimeline,
  refreshRepository,
  type ProjectModelComparison,
  type ProjectTimeline,
} from "@/lib/api/analysis-jobs";

const TERMINAL_JOB_STATUSES = new Set(["completed", "failed", "cancelled"]);

export function ProjectTimelinePanel({
  repositoryId,
}: {
  repositoryId: string;
}) {
  const router = useRouter();
  const [timeline, setTimeline] = useState<ProjectTimeline | null>(null);
  const [comparison, setComparison] = useState<ProjectModelComparison | null>(
    null,
  );
  const [refreshing, setRefreshing] = useState(false);
  const [stage, setStage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [showAll, setShowAll] = useState(false);
  const changeCounts = useMemo(() => {
    const counts = {
      newly_represented: 0,
      no_longer_represented: 0,
      modified: 0,
    };
    for (const change of comparison?.changes ?? [])
      counts[change.change_kind] += 1;
    return counts;
  }, [comparison]);

  useEffect(() => {
    let cancelled = false;
    void getProjectTimeline(repositoryId)
      .then(async (result) => {
        if (cancelled) return;
        setTimeline(result);
        if (result.snapshots.length > 1) {
          const changes = await getLatestProjectChanges(repositoryId);
          if (!cancelled) setComparison(changes);
        }
      })
      .catch((caught: unknown) => {
        if (!cancelled) {
          setError(
            caught instanceof Error
              ? caught.message
              : "Snapshot history is unavailable.",
          );
        }
      });
    return () => {
      cancelled = true;
    };
  }, [repositoryId]);

  async function analyzeLatestCommit() {
    setRefreshing(true);
    setError(null);
    try {
      let job = await refreshRepository(repositoryId);
      setStage(job.stage);
      while (!TERMINAL_JOB_STATUSES.has(job.status)) {
        await new Promise((resolve) => window.setTimeout(resolve, 1_000));
        job = await getAnalysisJob(job.id);
        setStage(job.stage);
      }
      if (job.status !== "completed") {
        throw new Error(job.error_message ?? "The snapshot refresh stopped.");
      }
      router.refresh();
    } catch (caught) {
      setError(
        caught instanceof Error
          ? caught.message
          : "The latest commit could not be analyzed.",
      );
    } finally {
      setRefreshing(false);
    }
  }

  return (
    <section className="project-timeline" aria-labelledby="timeline-heading">
      <header>
        <div>
          <GitCompareArrows aria-hidden="true" />
          <div>
            <span className="workspace-kicker">Project over time</span>
            <h2 id="timeline-heading">
              What changed between verified snapshots.
            </h2>
          </div>
        </div>
        <button
          type="button"
          onClick={() => void analyzeLatestCommit()}
          disabled={refreshing}
        >
          <RefreshCw aria-hidden="true" />
          {refreshing ? "Analyzing latest commit" : "Analyze latest commit"}
        </button>
      </header>

      {stage ? <p className="timeline-stage">{stage}</p> : null}
      {error ? <p className="timeline-error">{error}</p> : null}
      {!timeline ? (
        <p className="timeline-empty">Loading verified snapshot history…</p>
      ) : timeline.snapshots.length === 1 ? (
        <div className="timeline-empty">
          <strong>One verified snapshot</strong>
          <span>
            {timeline.snapshots[0].commit_sha.slice(0, 8)} is the current
            architectural baseline. Analyze a newer commit to unlock a
            source-backed comparison.
          </span>
        </div>
      ) : (
        <>
          <div className="timeline-commits">
            <span>
              <small>Previous model</small>
              {timeline.snapshots[1].commit_sha.slice(0, 8)}
            </span>
            <i aria-hidden="true" />
            <span>
              <small>Latest model</small>
              {timeline.snapshots[0].commit_sha.slice(0, 8)}
            </span>
            <small>{comparison?.changes.length ?? 0} model differences</small>
          </div>
          {comparison?.changes.length ? (
            <>
              <div
                className="timeline-summary"
                aria-label="Model difference summary"
              >
                <span>{changeCounts.modified} changed</span>
                <span>{changeCounts.newly_represented} newly represented</span>
                <span>
                  {changeCounts.no_longer_represented} no longer represented
                </span>
              </div>
              <p className="timeline-context">
                These are differences between two AI-generated, source-verified
                models—not direct claims that code was added or deleted.
              </p>
              <div className="timeline-changes">
                {(showAll
                  ? comparison.changes
                  : comparison.changes.slice(0, 6)
                ).map((change) => (
                  <article key={`${change.element_kind}:${change.element_id}`}>
                    <span data-change={change.change_kind}>
                      {changeLabel(change.change_kind)}
                    </span>
                    <div>
                      <strong>{change.label}</strong>
                      <p>{change.explanation}</p>
                    </div>
                    <small>{change.element_kind}</small>
                  </article>
                ))}
              </div>
              {comparison.changes.length > 6 ? (
                <button
                  className="timeline-show-all"
                  type="button"
                  onClick={() => setShowAll((current) => !current)}
                >
                  {showAll
                    ? "Show summary"
                    : `Show all ${comparison.changes.length} differences`}
                </button>
              ) : null}
            </>
          ) : (
            <p className="timeline-empty">
              The two verified architectural models are equivalent. Source files
              may have changed without moving a retained system boundary.
            </p>
          )}
        </>
      )}
    </section>
  );
}

function changeLabel(
  kind: ProjectModelComparison["changes"][number]["change_kind"],
): string {
  if (kind === "newly_represented") return "New in model";
  if (kind === "no_longer_represented") return "Not in model";
  return "Changed";
}
