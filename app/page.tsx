"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { parseGitHubRepository } from "@/lib/githubRepository";

const steps = [
  "Fetching repository metadata",
  "Reviewing README and structure",
  "Checking commit activity",
  "Inspecting dependencies",
  "Scanning package risk",
  "Generating report",
  "Preparing dashboard",
  "Complete",
];

const metricPages = [
  {
    name: "Code quality",
    path: "/metrics/code-quality",
    description: "Structure, maintainability, tests, and implementation discipline.",
  },
  {
    name: "Dependencies",
    path: "/metrics/dependencies",
    description: "Supply-chain posture, outdated packages, and package risk exposure.",
  },
];

const repoExamples = [
  "octocat/Hello-World",
  "facebook/react",
  "vercel/next.js",
  "tailwindlabs/tailwindcss",
];

const productNotes = [
  "Built for the decision before the deep dive: adopt, review carefully, or walk away.",
  "Combines maintainability signals with dependency and supply-chain risk in one verdict.",
  "Turns repository metadata into ranked actions instead of another wall of metrics.",
];

interface AnalysisError {
  title: string;
  message: string;
  hint: string;
}

function getAnalysisError(status: number, detail?: string): AnalysisError {
  if (status === 404) {
    return {
      title: "Repository not accessible",
      message: detail || "GitHub could not find that public repository.",
      hint: "Check the owner and repository name, and confirm the repository is public.",
    };
  }
  if (status === 429) {
    return {
      title: "GitHub limit reached",
      message: detail || "GitHub temporarily limited API requests.",
      hint: "Wait a few minutes or configure a valid GitHub token in the backend.",
    };
  }
  if (status >= 500) {
    return {
      title: "Analysis service needs attention",
      message: detail || `The backend returned an error (${status}).`,
      hint: "Confirm the FastAPI and Hun services are running, then retry.",
    };
  }
  return {
    title: "Analysis could not start",
    message: detail || `The request failed (${status}).`,
    hint: "Review the repository input and try again.",
  };
}

export default function Home() {
  const [repo, setRepo] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<AnalysisError | null>(null);
  const [currentStep, setCurrentStep] = useState(0);
  const requestController = useRef<AbortController | null>(null);
  const router = useRouter();
  const parsedRepository = parseGitHubRepository(repo);

  useEffect(() => {
    return () => requestController.current?.abort();
  }, []);

  const analyzeRepo = async (e: React.FormEvent) => {
    e.preventDefault();
    const repository = parseGitHubRepository(repo);
    if (!repository) {
      setError({
        title: "Enter a GitHub repository",
        message: "Use a full GitHub URL or owner/repository shorthand.",
        hint: "Example: https://github.com/vercel/next.js or vercel/next.js",
      });
      return;
    }

    setRepo(repository.url);
    setLoading(true);
    setError(null);
    setCurrentStep(0);
    const controller = new AbortController();
    requestController.current = controller;

    const stepInterval = setInterval(() => {
      setCurrentStep((prev) => Math.min(prev + 1, 6));
    }, 1400);

    try {
      const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
      const res = await fetch(`${apiUrl}/analyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ repo_url: repository.url }),
        signal: controller.signal,
      });

      if (!res.ok) {
        const errData = await res.json().catch(() => null);
        setError(getAnalysisError(res.status, errData?.detail));
        setLoading(false);
        return;
      }

      const data = await res.json();
      localStorage.setItem("repoIntelReport", JSON.stringify(data));
      clearInterval(stepInterval);
      setCurrentStep(7);

      setTimeout(() => {
        router.push("/results");
      }, 500);
    } catch (err: unknown) {
      if (err instanceof DOMException && err.name === "AbortError") {
        setError({
          title: "Analysis cancelled",
          message: "The repository request was stopped.",
          hint: "Your input is still here when you are ready to retry.",
        });
      } else {
        setError({
          title: "Backend unavailable",
          message: "RepoIntel could not reach the FastAPI analysis service.",
          hint: "Check that Hun is running the backend on port 8000, then retry.",
        });
      }
      setLoading(false);
    } finally {
      clearInterval(stepInterval);
      requestController.current = null;
    }
  };

  const cancelAnalysis = () => requestController.current?.abort();

  return (
    <main className="min-h-screen bg-[var(--bg-primary)] text-[var(--text-primary)]">
      <header className="sticky top-0 z-20 border-b border-white/8 bg-[rgba(10,12,16,0.84)] backdrop-blur-xl">
        <div className="mx-auto flex w-full max-w-6xl items-center justify-between px-4 py-4 sm:px-6">
          <Link href="/" className="text-base font-semibold tracking-[-0.03em] text-white">
            RepoIntel
          </Link>
          <nav className="flex items-center gap-1">
            <Link href="/" className="nav-link nav-link-active">
              Home
            </Link>
            <Link href="/results" className="nav-link">
              Dashboard
            </Link>
            <Link href="/metrics" className="nav-link">
              Metrics
            </Link>
          </nav>
        </div>
      </header>

      <section className="relative overflow-hidden">
        <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_top,rgba(125,166,255,0.14),transparent_45%)]" />
        <div className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-white/20 to-transparent" />

        <div className="relative z-10 mx-auto grid min-h-[calc(100svh-73px)] w-full max-w-6xl gap-14 px-4 py-14 sm:px-6 lg:grid-cols-[minmax(0,1.1fr)_minmax(320px,0.9fr)] lg:items-center lg:py-20">
          <motion.div
            initial={{ opacity: 0, y: 24 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.55, ease: "easeOut" }}
            className="max-w-3xl"
          >
            <Badge className="mb-5 border-white/10 bg-white/6 px-3 py-1 text-[11px] font-medium uppercase tracking-[0.24em] text-[var(--text-muted)]">
              Repository intelligence
            </Badge>

            <h1 className="max-w-3xl text-4xl font-semibold tracking-[-0.06em] text-white sm:text-5xl lg:text-7xl">
              Understand a codebase before you trust it.
            </h1>

            <p className="mt-6 max-w-2xl text-base leading-7 text-[var(--text-secondary)] sm:text-lg">
              Analyze any public GitHub repository for structure, maintenance,
              dependency risk, and documentation quality in one pass.
            </p>

            <form onSubmit={analyzeRepo} className="mt-10 max-w-2xl">
              <div className="rounded-[28px] border border-white/10 bg-white/[0.03] p-2 shadow-[0_18px_60px_rgba(0,0,0,0.28)]">
                <div className="flex flex-col gap-2 sm:flex-row">
                  <Input
                    type="text"
                    placeholder="Paste a GitHub repository URL"
                    className="h-14 flex-1 rounded-[22px] border-0 bg-transparent px-5 py-0 text-base text-white placeholder:text-[var(--text-muted)] focus-visible:ring-0 md:text-base"
                    value={repo}
                    onChange={(e) => {
                      setRepo(e.target.value);
                      if (error) setError(null);
                    }}
                    disabled={loading}
                    aria-label="GitHub repository URL"
                    aria-invalid={Boolean(repo && !parsedRepository)}
                    aria-describedby="repository-input-help"
                  />
                  <Button
                    type="submit"
                    disabled={loading}
                    className="h-14 rounded-[20px] bg-[var(--accent-blue)] px-6 text-sm font-medium text-slate-950 hover:bg-[var(--accent-blue-strong)] sm:min-w-42"
                  >
                    {loading ? "Analyzing..." : "Analyze repository"}
                  </Button>
                </div>
              </div>

              <div
                id="repository-input-help"
                className="mt-3 flex min-h-5 flex-wrap items-center justify-between gap-2 px-2 text-xs text-[var(--text-muted)]"
              >
                <span>Public repositories · full URL or owner/repository</span>
                {parsedRepository && !loading ? (
                  <span className="font-mono text-[var(--accent-blue)]">
                    Ready: {parsedRepository.slug}
                  </span>
                ) : null}
              </div>

              <div className="mt-4 flex flex-wrap items-center gap-2 text-sm text-[var(--text-muted)]">
                <span className="mr-1">Try:</span>
                {repoExamples.map((example) => {
                  const url = `https://github.com/${example}`;
                  const isSelected = repo === url;

                  return (
                    <button
                      key={example}
                      type="button"
                      onClick={() => setRepo(url)}
                      className={`rounded-full border px-3 py-1 font-mono text-xs transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ring)] ${
                        isSelected
                          ? "border-[var(--accent-blue)]/40 bg-[var(--accent-blue-dim)] text-white"
                          : "border-white/10 text-[var(--text-secondary)] hover:border-white/18 hover:text-white"
                      }`}
                    >
                      {example}
                    </button>
                  );
                })}
              </div>

              {loading ? (
                <div
                  className="mt-5 flex items-center justify-between gap-4 rounded-2xl border border-[var(--accent-blue)]/25 bg-[var(--accent-blue-dim)] px-4 py-3"
                  aria-live="polite"
                >
                  <div>
                    <div className="text-sm font-medium text-white">{steps[currentStep]}</div>
                    <div className="mt-1 text-xs text-[var(--text-secondary)]">
                      Analysis may take a minute for larger repositories.
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={cancelAnalysis}
                    className="rounded-full border border-white/12 px-3 py-1.5 text-xs text-[var(--text-secondary)] transition hover:border-white/25 hover:text-white"
                  >
                    Cancel
                  </button>
                </div>
              ) : null}

              {error ? (
                <div
                  className="mt-5 rounded-2xl border border-[var(--accent-red)]/30 bg-[var(--accent-red-dim)] px-4 py-4"
                  role="alert"
                >
                  <div className="text-sm font-semibold text-[var(--accent-red)]">{error.title}</div>
                  <div className="mt-1 text-sm text-[var(--text-primary)]">{error.message}</div>
                  <div className="mt-2 text-xs leading-5 text-[var(--text-secondary)]">{error.hint}</div>
                </div>
              ) : null}
            </form>

            <div className="mt-12 grid gap-6 border-t border-white/8 pt-8 sm:grid-cols-3">
              <div>
                <div className="text-xs uppercase tracking-[0.22em] text-[var(--text-muted)]">
                  Signal
                </div>
                <div className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">
                  Maintenance, supply chain, docs, and repo hygiene in one report.
                </div>
              </div>
              <div>
                <div className="text-xs uppercase tracking-[0.22em] text-[var(--text-muted)]">
                  Output
                </div>
                <div className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">
                  Scannable grades, structured findings, and risk summaries.
                </div>
              </div>
              <div>
                <div className="text-xs uppercase tracking-[0.22em] text-[var(--text-muted)]">
                  Audience
                </div>
                <div className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">
                  Students, reviewers, hiring managers, and maintainers.
                </div>
              </div>
            </div>
          </motion.div>

          <motion.aside
            initial={{ opacity: 0, y: 24 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.55, delay: 0.08, ease: "easeOut" }}
            className="lg:justify-self-end"
          >
            <Card className="border-white/10 bg-white/[0.035] p-6 shadow-[0_24px_80px_rgba(0,0,0,0.32)]">
              <div className="flex items-center justify-between">
                <div>
                  <div className="text-xs uppercase tracking-[0.22em] text-[var(--text-muted)]">
                    Analysis flow
                  </div>
                  <h2 className="mt-2 text-xl font-semibold text-white">
                    Clean report, low noise.
                  </h2>
                </div>
                <div className="rounded-full border border-white/10 px-3 py-1 text-xs text-[var(--text-secondary)]">
                  v2
                </div>
              </div>

              <div className="mt-6 space-y-3">
                {steps.map((step, index) => {
                  const isDone = index < currentStep;
                  const isActive = index === currentStep && loading;

                  return (
                    <div
                      key={step}
                      className="flex items-start gap-3 rounded-2xl border border-white/6 bg-black/10 px-4 py-3"
                    >
                      <div
                        className={`mt-0.5 flex h-6 w-6 flex-shrink-0 items-center justify-center rounded-full border text-xs ${
                          isDone
                            ? "border-[var(--accent-blue)] bg-[var(--accent-blue)]/16 text-[var(--accent-blue)]"
                            : isActive
                              ? "border-white/30 bg-white/8 text-white"
                              : "border-white/10 text-[var(--text-muted)]"
                        }`}
                      >
                        {isDone ? "✓" : index + 1}
                      </div>
                      <div className="min-w-0">
                        <div
                          className={`text-sm ${
                            isDone || isActive ? "text-white" : "text-[var(--text-secondary)]"
                          }`}
                        >
                          {step}
                        </div>
                        {isActive && (
                          <div className="mt-1 text-xs text-[var(--text-muted)]">
                            Working through repository signals now.
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </Card>
          </motion.aside>
        </div>
      </section>

      <section className="border-t border-white/8">
        <div className="mx-auto grid w-full max-w-6xl gap-10 px-4 py-16 sm:px-6 lg:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)]">
          <div>
            <div className="text-xs uppercase tracking-[0.22em] text-[var(--text-muted)]">
              Product focus
            </div>
            <h2 className="mt-3 max-w-lg text-3xl font-semibold tracking-[-0.04em] text-white">
              Minimal surface, practical outputs.
            </h2>
          </div>

          <div className="grid gap-4">
            {productNotes.map((note) => (
              <div
                key={note}
                className="border-b border-white/8 pb-4 text-sm leading-7 text-[var(--text-secondary)] last:border-b-0 last:pb-0"
              >
                {note}
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="border-t border-white/8">
        <div className="mx-auto w-full max-w-6xl px-4 py-16 sm:px-6">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <div className="text-xs uppercase tracking-[0.22em] text-[var(--text-muted)]">
                Available detail views
              </div>
              <h2 className="mt-3 text-3xl font-semibold tracking-[-0.04em] text-white">
                Start with the two views that already exist.
              </h2>
            </div>
            <Link href="/metrics" className="text-sm text-[var(--text-secondary)] transition hover:text-white">
              View all metrics
            </Link>
          </div>

          <div className="mt-10 grid gap-5 md:grid-cols-2">
            {metricPages.map((metric) => (
              <Link
                key={metric.name}
                href={metric.path}
                className="group rounded-[28px] border border-white/8 bg-white/[0.02] p-6 transition hover:border-white/16 hover:bg-white/[0.04]"
              >
                <div className="flex items-center justify-between">
                  <h3 className="text-xl font-medium text-white">{metric.name}</h3>
                  <span className="text-sm text-[var(--text-muted)] transition group-hover:text-white">
                    Open
                  </span>
                </div>
                <p className="mt-4 max-w-md text-sm leading-7 text-[var(--text-secondary)]">
                  {metric.description}
                </p>
              </Link>
            ))}
          </div>
        </div>
      </section>
    </main>
  );
}
