"use client";

import { useEffect, useState } from "react";
import {
  Box,
  ExternalLink,
  GitCommitHorizontal,
  GitPullRequest,
  Network,
} from "lucide-react";

import {
  analyzeRepository,
  type RepositoryAnalysis,
} from "@/lib/api/repository-analysis";
import { GitHubIcon } from "@/components/github-icon";
import { formatCompactNumber, formatRelativeTime } from "@/lib/format";

const DEMO_REPOSITORY = "vercel/next.js";

export function LiveProductPreview() {
  const [analysis, setAnalysis] = useState<RepositoryAnalysis | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    analyzeRepository(DEMO_REPOSITORY, controller.signal)
      .then(setAnalysis)
      .catch((reason: unknown) => {
        if (reason instanceof DOMException && reason.name === "AbortError")
          return;
        setError(
          reason instanceof Error ? reason.message : "Preview unavailable.",
        );
      });
    return () => controller.abort();
  }, []);

  if (error) {
    return (
      <div className="product-preview preview-state">
        <Network aria-hidden="true" />
        <strong>Live preview unavailable</strong>
        <p>{error}</p>
      </div>
    );
  }

  if (!analysis) {
    return (
      <div
        className="product-preview preview-skeleton"
        aria-label="Loading live repository preview"
      >
        <div className="skeleton-line skeleton-line-short" />
        <div className="skeleton-block" />
        <div className="preview-skeleton-grid">
          <div className="skeleton-block" />
          <div className="skeleton-block" />
        </div>
      </div>
    );
  }

  const topDirectories = analysis.structure.files
    .filter((node) => node.kind === "directory" && node.parent_id === null)
    .slice(0, 5);

  return (
    <div className="product-preview">
      <div className="preview-titlebar">
        <div className="preview-repository">
          <GitHubIcon width={16} height={16} />
          <strong>{analysis.repository.full_name}</strong>
          <span>{analysis.repository.default_branch}</span>
          <span>★ {formatCompactNumber(analysis.repository.stars)}</span>
        </div>
        <span>Live GitHub data</span>
      </div>
      <div className="preview-tabs" aria-hidden="true">
        <span className="active">Catch-up</span>
        <span>Architecture</span>
        <span>Changes</span>
        <span>Evidence</span>
      </div>
      <div className="preview-content">
        <section className="preview-briefing">
          <div className="section-label">Briefing</div>
          <p>{analysis.briefing.summary}</p>
          <ul>
            {analysis.briefing.highlights.slice(0, 3).map((highlight) => (
              <li key={highlight}>{highlight}</li>
            ))}
          </ul>
        </section>
        <aside className="preview-architecture">
          <div className="preview-section-heading">
            <div>
              <div className="section-label">Architecture</div>
              <p>{analysis.structure.file_count} files mapped</p>
            </div>
            <Network aria-hidden="true" size={18} />
          </div>
          <div className="mini-map">
            <span className="map-root">{analysis.repository.name}</span>
            {topDirectories.map((directory) => (
              <span key={directory.id}>{directory.name}</span>
            ))}
          </div>
        </aside>
        <section className="preview-list">
          <div className="section-label">Recent pull requests</div>
          {analysis.pull_requests.slice(0, 4).map((pullRequest) => (
            <a
              href={pullRequest.url}
              target="_blank"
              rel="noreferrer"
              key={pullRequest.number}
            >
              <GitPullRequest aria-hidden="true" size={13} />
              <span>#{pullRequest.number}</span>
              <strong>{pullRequest.title}</strong>
              <time>{formatRelativeTime(pullRequest.updated_at)}</time>
            </a>
          ))}
        </section>
        <section className="preview-list">
          <div className="section-label">Recent commits</div>
          {analysis.commits.slice(0, 4).map((commit) => (
            <a
              href={commit.url}
              target="_blank"
              rel="noreferrer"
              key={commit.sha}
            >
              <GitCommitHorizontal aria-hidden="true" size={13} />
              <span>{commit.short_sha}</span>
              <strong>{commit.message}</strong>
              <time>{formatRelativeTime(commit.authored_at)}</time>
            </a>
          ))}
        </section>
        <section className="preview-evidence">
          <div className="section-label">Evidence</div>
          {analysis.briefing.evidence.slice(0, 4).map((evidence) => (
            <a
              href={evidence.url}
              target="_blank"
              rel="noreferrer"
              key={`${evidence.kind}:${evidence.url}`}
            >
              <Box aria-hidden="true" size={14} />
              <span>{evidence.label}</span>
              <ExternalLink aria-hidden="true" size={12} />
            </a>
          ))}
        </section>
      </div>
    </div>
  );
}
