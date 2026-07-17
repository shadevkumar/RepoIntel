"use client";

import { useState } from "react";
import {
  AlertCircle,
  ArrowUpRight,
  CheckCircle2,
  CircleDot,
  FileCode2,
  Folder,
  GitCommitHorizontal,
  GitPullRequest,
  Link2,
  Network,
  Star,
} from "lucide-react";

import { BrandMark } from "@/components/brand-mark";
import { GitHubIcon } from "@/components/github-icon";
import { RepositoryInput } from "@/components/repository-input";
import type { RepositoryAnalysis } from "@/lib/api/repository-analysis";
import { formatCompactNumber, formatRelativeTime } from "@/lib/format";

type WorkspaceTab = "catch-up" | "architecture" | "changes" | "evidence";

const tabs: ReadonlyArray<{ id: WorkspaceTab; label: string }> = [
  { id: "catch-up", label: "Catch-up" },
  { id: "architecture", label: "Architecture" },
  { id: "changes", label: "Changes" },
  { id: "evidence", label: "Evidence" },
];

export function RepositoryWorkspace({
  analysis,
}: {
  analysis: RepositoryAnalysis;
}) {
  const [activeTab, setActiveTab] = useState<WorkspaceTab>("catch-up");
  const { repository } = analysis;

  return (
    <main className="workspace-page">
      <header className="workspace-global-header">
        <BrandMark />
        <RepositoryInput compact initialValue={repository.full_name} />
        <a
          href={repository.url}
          target="_blank"
          rel="noreferrer"
          className="workspace-github-link"
        >
          <GitHubIcon width={16} height={16} /> Open on GitHub{" "}
          <ArrowUpRight aria-hidden="true" size={14} />
        </a>
      </header>

      <section className="workspace-frame">
        <div className="workspace-titlebar">
          <div className="workspace-repository-title">
            <Network aria-hidden="true" size={18} />
            <h1>{repository.full_name}</h1>
            <span>{repository.default_branch}</span>
            <span>
              <Star aria-hidden="true" size={13} />{" "}
              {formatCompactNumber(repository.stars)}
            </span>
          </div>
          <div className="workspace-freshness">
            Generated {formatRelativeTime(analysis.generated_at)}
            <span aria-hidden="true" />
            Live GitHub snapshot
          </div>
        </div>

        <div
          className="workspace-tabs"
          role="tablist"
          aria-label="Repository views"
        >
          {tabs.map((tab) => (
            <button
              key={tab.id}
              role="tab"
              type="button"
              aria-selected={activeTab === tab.id}
              aria-controls={`workspace-panel-${tab.id}`}
              id={`workspace-tab-${tab.id}`}
              className={activeTab === tab.id ? "active" : undefined}
              onClick={() => setActiveTab(tab.id)}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <div
          className="workspace-panel"
          role="tabpanel"
          id={`workspace-panel-${activeTab}`}
          aria-labelledby={`workspace-tab-${activeTab}`}
        >
          {activeTab === "catch-up" ? (
            <CatchUpView analysis={analysis} />
          ) : null}
          {activeTab === "architecture" ? (
            <ArchitectureView analysis={analysis} />
          ) : null}
          {activeTab === "changes" ? <ChangesView analysis={analysis} /> : null}
          {activeTab === "evidence" ? (
            <EvidenceView analysis={analysis} />
          ) : null}
        </div>
      </section>
    </main>
  );
}

function CatchUpView({ analysis }: { analysis: RepositoryAnalysis }) {
  return (
    <div className="catchup-layout">
      <section className="workspace-card briefing-card">
        <PanelHeading title="Briefing" detail="Current repository snapshot" />
        <h2>{analysis.briefing.headline}</h2>
        <p>{analysis.briefing.summary}</p>
        <ul className="briefing-highlights">
          {analysis.briefing.highlights.map((highlight) => (
            <li key={highlight}>
              <CheckCircle2 aria-hidden="true" size={16} />
              {highlight}
            </li>
          ))}
        </ul>
      </section>

      <RepositoryMap analysis={analysis} />

      <ActivityList
        title="Recent pull requests"
        items={analysis.pull_requests.slice(0, 6).map((item) => ({
          key: String(item.number),
          prefix: `#${item.number}`,
          title: item.title,
          detail: formatRelativeTime(item.updated_at),
          url: item.url,
          icon: <GitPullRequest aria-hidden="true" size={14} />,
        }))}
      />

      <ActivityList
        title="Recent commits"
        items={analysis.commits.slice(0, 6).map((item) => ({
          key: item.sha,
          prefix: item.short_sha,
          title: item.message,
          detail: formatRelativeTime(item.authored_at),
          url: item.url,
          icon: <GitCommitHorizontal aria-hidden="true" size={14} />,
        }))}
      />

      <section className="workspace-card attention-card">
        <PanelHeading
          title="Needs attention"
          detail="Signals from recent activity"
        />
        <ul>
          {analysis.briefing.attention_items.map((item) => (
            <li key={item}>
              <AlertCircle aria-hidden="true" size={15} />
              {item}
            </li>
          ))}
        </ul>
      </section>

      <EvidenceRail analysis={analysis} />
    </div>
  );
}

function ArchitectureView({ analysis }: { analysis: RepositoryAnalysis }) {
  const directories = analysis.structure.files.filter(
    (node) => node.kind === "directory",
  );
  const files = analysis.structure.files.filter((node) => node.kind === "file");
  return (
    <div className="architecture-layout">
      <RepositoryMap analysis={analysis} expanded />
      <section className="workspace-card language-card">
        <PanelHeading
          title="Language composition"
          detail="Reported by GitHub"
        />
        <div className="language-list">
          {analysis.structure.languages.slice(0, 8).map((language) => (
            <div key={language.name}>
              <span>
                <strong>{language.name}</strong>
                <small>{language.percentage.toFixed(1)}%</small>
              </span>
              <i>
                <b style={{ width: `${Math.max(language.percentage, 1)}%` }} />
              </i>
            </div>
          ))}
        </div>
      </section>
      <section className="workspace-card repository-tree-card">
        <PanelHeading
          title="Repository structure"
          detail={`${analysis.structure.file_count} files · ${analysis.structure.directory_count} directories`}
        />
        <div className="repository-tree-list">
          {[...directories.slice(0, 12), ...files.slice(0, 12)].map((node) => (
            <a
              href={node.github_url}
              target="_blank"
              rel="noreferrer"
              key={node.id}
            >
              {node.kind === "directory" ? (
                <Folder aria-hidden="true" size={15} />
              ) : (
                <FileCode2 aria-hidden="true" size={15} />
              )}
              <span>{node.path}</span>
              <ArrowUpRight aria-hidden="true" size={13} />
            </a>
          ))}
        </div>
      </section>
    </div>
  );
}

function ChangesView({ analysis }: { analysis: RepositoryAnalysis }) {
  return (
    <div className="changes-layout">
      <ActivityList
        title="Pull requests"
        items={analysis.pull_requests.map((item) => ({
          key: String(item.number),
          prefix: `#${item.number}`,
          title: item.title,
          detail: `${item.author_login} · ${item.state} · ${formatRelativeTime(item.updated_at)}`,
          url: item.url,
          icon: <GitPullRequest aria-hidden="true" size={14} />,
        }))}
      />
      <ActivityList
        title="Commits"
        items={analysis.commits.map((item) => ({
          key: item.sha,
          prefix: item.short_sha,
          title: item.message,
          detail: `${item.author_name} · ${formatRelativeTime(item.authored_at)}`,
          url: item.url,
          icon: <GitCommitHorizontal aria-hidden="true" size={14} />,
        }))}
      />
      <section className="workspace-card issue-card">
        <PanelHeading
          title="Issues"
          detail={`${analysis.issues.length} recently updated`}
        />
        <div className="issue-list">
          {analysis.issues.map((issue) => (
            <a
              href={issue.url}
              target="_blank"
              rel="noreferrer"
              key={issue.number}
            >
              <CircleDot aria-hidden="true" size={15} />
              <span>
                <strong>
                  #{issue.number} {issue.title}
                </strong>
                <small>
                  {issue.author_login} · {issue.state} ·{" "}
                  {formatRelativeTime(issue.updated_at)}
                </small>
              </span>
              <ArrowUpRight aria-hidden="true" size={13} />
            </a>
          ))}
        </div>
      </section>
    </div>
  );
}

function EvidenceView({ analysis }: { analysis: RepositoryAnalysis }) {
  const startingFiles = analysis.briefing.suggested_starting_points
    .map((path) => analysis.structure.files.find((node) => node.path === path))
    .filter((node) => node !== undefined);
  return (
    <div className="evidence-view-layout">
      <section className="workspace-card evidence-index-card">
        <PanelHeading
          title="Evidence index"
          detail="Direct sources for this briefing"
        />
        <div className="evidence-index">
          {analysis.briefing.evidence.map((evidence) => (
            <a
              href={evidence.url}
              target="_blank"
              rel="noreferrer"
              key={`${evidence.kind}:${evidence.url}`}
            >
              <Link2 aria-hidden="true" size={15} />
              <span>
                <small>{evidence.kind.replace("_", " ")}</small>
                <strong>{evidence.label}</strong>
              </span>
              <ArrowUpRight aria-hidden="true" size={13} />
            </a>
          ))}
        </div>
      </section>
      <section className="workspace-card starting-points-card">
        <PanelHeading
          title="Read first"
          detail="Suggested repository entry points"
        />
        {startingFiles.length ? (
          startingFiles.map((file) => (
            <a
              href={file.github_url}
              target="_blank"
              rel="noreferrer"
              key={file.id}
            >
              <FileCode2 aria-hidden="true" size={16} />
              <span>{file.path}</span>
              <ArrowUpRight aria-hidden="true" size={13} />
            </a>
          ))
        ) : (
          <p>No common entry-point files were found in the returned tree.</p>
        )}
      </section>
      <section className="workspace-card contributor-card">
        <PanelHeading
          title="Contributors"
          detail="Latest public contribution snapshot"
        />
        {analysis.contributors.map((contributor) => (
          <a
            href={contributor.profile_url}
            target="_blank"
            rel="noreferrer"
            key={contributor.login}
          >
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={contributor.avatar_url} alt="" />
            <span>
              <strong>{contributor.login}</strong>
              <small>{contributor.contributions} contributions</small>
            </span>
            <ArrowUpRight aria-hidden="true" size={13} />
          </a>
        ))}
      </section>
    </div>
  );
}

function RepositoryMap({
  analysis,
  expanded = false,
}: {
  analysis: RepositoryAnalysis;
  expanded?: boolean;
}) {
  const topDirectories = analysis.structure.files
    .filter((node) => node.kind === "directory" && node.parent_id === null)
    .slice(0, expanded ? 12 : 6);
  return (
    <section
      className={`workspace-card repository-map-card${expanded ? " expanded" : ""}`}
    >
      <PanelHeading
        title="Architecture"
        detail={`${analysis.structure.file_count} files mapped`}
      />
      <div className="repository-map">
        <div className="repository-map-root">
          <Network aria-hidden="true" size={16} />
          {analysis.repository.name}
        </div>
        <div className="repository-map-nodes">
          {topDirectories.map((directory) => (
            <a
              href={directory.github_url}
              target="_blank"
              rel="noreferrer"
              key={directory.id}
            >
              <Folder aria-hidden="true" size={14} />
              {directory.name}
            </a>
          ))}
        </div>
      </div>
    </section>
  );
}

function EvidenceRail({ analysis }: { analysis: RepositoryAnalysis }) {
  return (
    <section className="workspace-card evidence-rail">
      <PanelHeading
        title="Evidence"
        detail={`${analysis.briefing.evidence.length} linked sources`}
      />
      <div>
        {analysis.briefing.evidence.slice(0, 5).map((evidence) => (
          <a
            href={evidence.url}
            target="_blank"
            rel="noreferrer"
            key={`${evidence.kind}:${evidence.url}`}
          >
            <Link2 aria-hidden="true" size={14} />
            <span>{evidence.label}</span>
            <ArrowUpRight aria-hidden="true" size={12} />
          </a>
        ))}
      </div>
    </section>
  );
}

interface ActivityItem {
  key: string;
  prefix: string;
  title: string;
  detail: string;
  url: string;
  icon: React.ReactNode;
}

function ActivityList({
  title,
  items,
}: {
  title: string;
  items: ActivityItem[];
}) {
  return (
    <section className="workspace-card activity-card">
      <PanelHeading title={title} detail={`${items.length} items`} />
      <div className="activity-list">
        {items.map((item) => (
          <a href={item.url} target="_blank" rel="noreferrer" key={item.key}>
            {item.icon}
            <code>{item.prefix}</code>
            <strong>{item.title}</strong>
            <time>{item.detail}</time>
          </a>
        ))}
      </div>
    </section>
  );
}

function PanelHeading({ title, detail }: { title: string; detail: string }) {
  return (
    <div className="panel-heading">
      <span>{title}</span>
      <small>{detail}</small>
    </div>
  );
}
