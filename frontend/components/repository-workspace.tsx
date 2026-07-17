"use client";

import { useState } from "react";
import {
  AlertCircle,
  ArrowRight,
  ArrowUpRight,
  Check,
  CircleDot,
  FileCode2,
  Folder,
  GitBranch,
  GitCommitHorizontal,
  GitPullRequest,
  Link2,
  Star,
  Users,
} from "lucide-react";

import { BrandMark } from "@/components/brand-mark";
import { GitHubIcon } from "@/components/github-icon";
import { RepositoryInput } from "@/components/repository-input";
import type { RepositoryAnalysis } from "@/lib/api/repository-analysis";
import { formatCompactNumber, formatRelativeTime } from "@/lib/format";

type WorkspaceTab = "brief" | "map" | "activity" | "sources";

const tabs: ReadonlyArray<{ id: WorkspaceTab; label: string }> = [
  { id: "brief", label: "Brief" },
  { id: "map", label: "Map" },
  { id: "activity", label: "Activity" },
  { id: "sources", label: "Sources" },
];

export function RepositoryWorkspace({
  analysis,
}: {
  analysis: RepositoryAnalysis;
}) {
  const [activeTab, setActiveTab] = useState<WorkspaceTab>("brief");
  const { repository } = analysis;

  return (
    <main className="workspace-page">
      <header className="workspace-global-header">
        <BrandMark />
        <RepositoryInput compact initialValue={repository.full_name} />
        <a
          className="workspace-github-link"
          href={repository.url}
          target="_blank"
          rel="noreferrer"
        >
          Open on GitHub <ArrowUpRight aria-hidden="true" />
        </a>
      </header>

      <section className="workspace-shell">
        <div className="workspace-repository-band">
          <div>
            <GitHubIcon width={34} height={34} />
            <h1>{repository.full_name}</h1>
          </div>
          <dl>
            <div>
              <dt className="sr-only">Branch</dt>
              <dd>
                <GitBranch aria-hidden="true" /> {repository.default_branch}
              </dd>
            </div>
            <div>
              <dt className="sr-only">Stars</dt>
              <dd>
                <Star aria-hidden="true" />{" "}
                {formatCompactNumber(repository.stars)} stars
              </dd>
            </div>
            <div className="snapshot-status">
              <dt className="sr-only">Status</dt>
              <dd>
                <i aria-hidden="true" /> Live GitHub snapshot
              </dd>
            </div>
          </dl>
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
          {activeTab === "brief" ? <BriefView analysis={analysis} /> : null}
          {activeTab === "map" ? <MapView analysis={analysis} /> : null}
          {activeTab === "activity" ? (
            <ActivityView analysis={analysis} />
          ) : null}
          {activeTab === "sources" ? <SourcesView analysis={analysis} /> : null}
        </div>
      </section>

      <footer className="workspace-footer">
        <BrandMark />
        <span>Source-backed intelligence for engineering teams.</span>
        <span>Generated {formatRelativeTime(analysis.generated_at)}</span>
      </footer>
    </main>
  );
}

function BriefView({ analysis }: { analysis: RepositoryAnalysis }) {
  const evidence = analysis.briefing.evidence;

  return (
    <div className="brief-view">
      <div className="brief-main">
        <header className="workspace-editorial-heading">
          <h2>Here&apos;s what moved in the latest snapshot.</h2>
          <p>
            A source-backed read of the repository&apos;s structure, active
            work, owners, and open attention.
          </p>
        </header>

        <section className="short-version workspace-section">
          <h3>The short version</h3>
          <p>{analysis.briefing.summary}</p>
          <ul>
            {analysis.briefing.highlights.map((highlight, index) => {
              const source =
                evidence[(index + 1) % Math.max(evidence.length, 1)];
              return (
                <li key={highlight}>
                  <span>
                    <Check aria-hidden="true" />
                  </span>
                  <p>{highlight}</p>
                  {source ? (
                    <a href={source.url} target="_blank" rel="noreferrer">
                      {source.kind.replace("_", " ")}{" "}
                      <ArrowUpRight aria-hidden="true" />
                    </a>
                  ) : null}
                </li>
              );
            })}
          </ul>
        </section>

        <div className="brief-data-grid workspace-section">
          <WhereWorkLives analysis={analysis} />
          <WhatIsMoving analysis={analysis} />
        </div>

        <div className="brief-bottom-grid workspace-section">
          <NeedsAttention analysis={analysis} />
          <ClosestToWork analysis={analysis} />
        </div>
      </div>

      <SourceRail analysis={analysis} />
    </div>
  );
}

function WhereWorkLives({ analysis }: { analysis: RepositoryAnalysis }) {
  const nodes = analysis.structure.files.slice(0, 8);

  return (
    <section className="editorial-data-section">
      <SectionHeading
        title="Where the work lives"
        detail={`${analysis.structure.file_count} files mapped`}
      />
      <div className="repository-open-tree">
        <div className="tree-root">
          <GitBranch aria-hidden="true" /> {analysis.repository.full_name}
        </div>
        {nodes.map((node) => (
          <a
            href={node.github_url}
            target="_blank"
            rel="noreferrer"
            key={node.id}
          >
            {node.kind === "directory" ? (
              <Folder aria-hidden="true" />
            ) : (
              <FileCode2 aria-hidden="true" />
            )}
            <span>{node.path}</span>
            <ArrowUpRight aria-hidden="true" />
          </a>
        ))}
      </div>
    </section>
  );
}

function WhatIsMoving({ analysis }: { analysis: RepositoryAnalysis }) {
  const items: MovementItem[] = [
    ...analysis.commits.slice(0, 3).map((item) => ({
      id: `commit-${item.sha}`,
      kind: "Commit",
      title: item.message,
      byline: item.author_name,
      when: formatRelativeTime(item.authored_at),
      url: item.url,
    })),
    ...analysis.pull_requests.slice(0, 3).map((item) => ({
      id: `pr-${item.number}`,
      kind: "Pull request",
      title: item.title,
      byline: item.author_login,
      when: formatRelativeTime(item.updated_at),
      url: item.url,
    })),
  ].slice(0, 6);

  return (
    <section className="editorial-data-section">
      <SectionHeading
        title="What is moving"
        detail={`${items.length} recent signals`}
      />
      <MovementList items={items} />
    </section>
  );
}

function NeedsAttention({ analysis }: { analysis: RepositoryAnalysis }) {
  return (
    <section className="editorial-data-section attention-section">
      <SectionHeading title="Needs attention" detail="Open work and signals" />
      <ul>
        {analysis.briefing.attention_items.map((item) => (
          <li key={item}>
            <AlertCircle aria-hidden="true" />
            <span>{item}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}

function ClosestToWork({ analysis }: { analysis: RepositoryAnalysis }) {
  return (
    <section className="editorial-data-section people-section">
      <SectionHeading
        title="Closest to the work"
        detail="Latest contribution snapshot"
      />
      <div>
        {analysis.contributors.slice(0, 5).map((contributor) => (
          <a
            href={contributor.profile_url}
            target="_blank"
            rel="noreferrer"
            key={contributor.login}
          >
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={contributor.avatar_url} alt="" />
            <strong>{contributor.login}</strong>
            <span>{contributor.contributions} contributions</span>
          </a>
        ))}
      </div>
    </section>
  );
}

function SourceRail({ analysis }: { analysis: RepositoryAnalysis }) {
  return (
    <aside className="source-rail">
      <h3>Sources, not guesses</h3>
      <div>
        {analysis.briefing.evidence.slice(0, 9).map((source) => (
          <a
            href={source.url}
            target="_blank"
            rel="noreferrer"
            key={`${source.kind}:${source.url}`}
          >
            <SourceIcon kind={source.kind} />
            <span>
              <small>{source.kind.replace("_", " ")}</small>
              <strong>{source.label}</strong>
            </span>
            <ArrowUpRight aria-hidden="true" />
          </a>
        ))}
      </div>
      <button
        type="button"
        onClick={() =>
          document.getElementById("workspace-tab-sources")?.click()
        }
      >
        View every source <ArrowRight aria-hidden="true" />
      </button>
    </aside>
  );
}

function MapView({ analysis }: { analysis: RepositoryAnalysis }) {
  const directories = analysis.structure.files.filter(
    (node) => node.kind === "directory",
  );
  const files = analysis.structure.files.filter((node) => node.kind === "file");

  return (
    <div className="single-view">
      <header className="workspace-editorial-heading compact">
        <h2>Where the work lives.</h2>
        <p>
          {analysis.structure.file_count} files across{" "}
          {analysis.structure.directory_count} directories, read from the
          current {analysis.repository.default_branch} branch.
        </p>
      </header>
      <section
        className="language-strip workspace-section"
        aria-label="Language composition"
      >
        {analysis.structure.languages.slice(0, 6).map((language) => (
          <div
            key={language.name}
            style={{ flexGrow: Math.max(language.percentage, 3) }}
          >
            <span>{language.name}</span>
            <strong>{language.percentage.toFixed(1)}%</strong>
          </div>
        ))}
      </section>
      <div className="map-columns workspace-section">
        <RepositoryNodeList
          title="Directories"
          nodes={directories.slice(0, 30)}
        />
        <RepositoryNodeList title="Files" nodes={files.slice(0, 30)} />
      </div>
    </div>
  );
}

function ActivityView({ analysis }: { analysis: RepositoryAnalysis }) {
  return (
    <div className="single-view">
      <header className="workspace-editorial-heading compact">
        <h2>What is moving.</h2>
        <p>
          Recent implementation, review, and issue activity—each row linked to
          its GitHub source.
        </p>
      </header>
      <div className="activity-columns workspace-section">
        <MovementSection
          title="Pull requests"
          items={analysis.pull_requests.map((item) => ({
            id: `pr-${item.number}`,
            kind: `#${item.number}`,
            title: item.title,
            byline: `${item.author_login} · ${item.state}`,
            when: formatRelativeTime(item.updated_at),
            url: item.url,
          }))}
        />
        <MovementSection
          title="Commits"
          items={analysis.commits.map((item) => ({
            id: item.sha,
            kind: item.short_sha,
            title: item.message,
            byline: item.author_name,
            when: formatRelativeTime(item.authored_at),
            url: item.url,
          }))}
        />
        <MovementSection
          title="Issues"
          items={analysis.issues.map((item) => ({
            id: `issue-${item.number}`,
            kind: `#${item.number}`,
            title: item.title,
            byline: `${item.author_login} · ${item.state}`,
            when: formatRelativeTime(item.updated_at),
            url: item.url,
          }))}
        />
      </div>
    </div>
  );
}

function SourcesView({ analysis }: { analysis: RepositoryAnalysis }) {
  const startingFiles = analysis.briefing.suggested_starting_points
    .map((path) => analysis.structure.files.find((node) => node.path === path))
    .filter((node) => node !== undefined);

  return (
    <div className="single-view">
      <header className="workspace-editorial-heading compact">
        <h2>Sources, not guesses.</h2>
        <p>
          Every claim in the brief stays connected to the repository evidence
          behind it.
        </p>
      </header>
      <div className="sources-directory workspace-section">
        <section>
          <SectionHeading
            title="Evidence directory"
            detail={`${analysis.briefing.evidence.length} sources`}
          />
          {analysis.briefing.evidence.map((source) => (
            <a
              href={source.url}
              target="_blank"
              rel="noreferrer"
              key={`${source.kind}:${source.url}`}
            >
              <SourceIcon kind={source.kind} />
              <span>
                <small>{source.kind.replace("_", " ")}</small>
                <strong>{source.label}</strong>
              </span>
              <ArrowUpRight aria-hidden="true" />
            </a>
          ))}
        </section>
        <section>
          <SectionHeading title="Read first" detail="Suggested entry points" />
          {startingFiles.map((file) => (
            <a
              href={file.github_url}
              target="_blank"
              rel="noreferrer"
              key={file.id}
            >
              <FileCode2 aria-hidden="true" />
              <span>
                <small>file</small>
                <strong>{file.path}</strong>
              </span>
              <ArrowUpRight aria-hidden="true" />
            </a>
          ))}
          <div className="sources-people">
            <SectionHeading title="Contributors" detail="Closest to the work" />
            {analysis.contributors.slice(0, 8).map((contributor) => (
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
                <ArrowUpRight aria-hidden="true" />
              </a>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}

interface MovementItem {
  id: string;
  kind: string;
  title: string;
  byline: string;
  when: string;
  url: string;
}

function MovementSection({
  title,
  items,
}: {
  title: string;
  items: MovementItem[];
}) {
  return (
    <section className="movement-section">
      <SectionHeading title={title} detail={`${items.length} items`} />
      <MovementList items={items} />
    </section>
  );
}

function MovementList({ items }: { items: MovementItem[] }) {
  return (
    <div className="movement-list">
      {items.map((item) => (
        <a href={item.url} target="_blank" rel="noreferrer" key={item.id}>
          <MovementIcon kind={item.kind} />
          <span>
            <small>{item.kind}</small>
            <strong>{item.title}</strong>
            <em>{item.byline}</em>
          </span>
          <time>{item.when}</time>
          <ArrowUpRight aria-hidden="true" />
        </a>
      ))}
    </div>
  );
}

function RepositoryNodeList({
  title,
  nodes,
}: {
  title: string;
  nodes: RepositoryAnalysis["structure"]["files"];
}) {
  return (
    <section className="repository-node-list">
      <SectionHeading title={title} detail={`${nodes.length} shown`} />
      {nodes.map((node) => (
        <a
          href={node.github_url}
          target="_blank"
          rel="noreferrer"
          key={node.id}
        >
          {node.kind === "directory" ? (
            <Folder aria-hidden="true" />
          ) : (
            <FileCode2 aria-hidden="true" />
          )}
          <span>{node.path}</span>
          <ArrowUpRight aria-hidden="true" />
        </a>
      ))}
    </section>
  );
}

function SectionHeading({ title, detail }: { title: string; detail: string }) {
  return (
    <header className="data-heading">
      <h3>{title}</h3>
      <span>{detail}</span>
    </header>
  );
}

function MovementIcon({ kind }: { kind: string }) {
  if (kind.toLowerCase().includes("pull") || kind.startsWith("#"))
    return <GitPullRequest aria-hidden="true" />;
  return <GitCommitHorizontal aria-hidden="true" />;
}

function SourceIcon({ kind }: { kind: string }) {
  if (kind === "pull_request") return <GitPullRequest aria-hidden="true" />;
  if (kind === "issue") return <CircleDot aria-hidden="true" />;
  if (kind === "file") return <FileCode2 aria-hidden="true" />;
  if (kind === "contributor") return <Users aria-hidden="true" />;
  if (kind === "repository") return <GitHubIcon width={19} height={19} />;
  return <Link2 aria-hidden="true" />;
}
