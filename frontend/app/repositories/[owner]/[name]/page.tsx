import type { Metadata } from "next";
import Link from "next/link";

import { RepositoryWorkspace } from "@/components/repository-workspace";
import {
  analyzeRepository,
  RepoIntelApiError,
} from "@/lib/api/repository-analysis";

interface RepositoryPageProps {
  params: Promise<{ owner: string; name: string }>;
}

export async function generateMetadata({
  params,
}: RepositoryPageProps): Promise<Metadata> {
  const { owner, name } = await params;
  return { title: `${owner}/${name}` };
}

export default async function RepositoryPage({ params }: RepositoryPageProps) {
  const { owner, name } = await params;
  const repositoryUrl = `https://github.com/${encodeURIComponent(owner)}/${encodeURIComponent(name)}`;

  const result = await analyzeRepository(repositoryUrl)
    .then((analysis) => ({ analysis, error: null, status: null }))
    .catch((error: unknown) => ({
      analysis: null,
      error:
        error instanceof RepoIntelApiError
          ? error.message
          : "RepoIntel could not load this repository.",
      status: error instanceof RepoIntelApiError ? error.status : 500,
    }));

  if (!result.analysis) {
    const isRateLimited = result.status === 429;

    return (
      <main className="repository-error-page grid-surface">
        <div>
          <AlertMark />
          <section>
            <span className="error-eyebrow">
              {isRateLimited ? "GitHub request allowance" : "Analysis error"}
            </span>
            <h1>
              {isRateLimited
                ? "GitHub needs a minute."
                : "This repository could not be read."}
            </h1>
            <p>{result.error}</p>
            {isRateLimited ? (
              <p className="rate-limit-note">
                RepoIntel reads metadata, activity, contributors, languages, and
                file structure. Without a token, those requests share
                GitHub&apos;s anonymous hourly allowance for this machine. The
                homepage no longer spends that allowance automatically.
              </p>
            ) : null}
            <div className="error-actions">
              <Link href="/">Try another repository</Link>
              <a
                href="https://github.com/settings/personal-access-tokens/new"
                target="_blank"
                rel="noreferrer"
              >
                Create a read-only token
              </a>
            </div>
          </section>
        </div>
      </main>
    );
  }

  return <RepositoryWorkspace analysis={result.analysis} />;
}

function AlertMark() {
  return (
    <span className="alert-mark" aria-hidden="true">
      !
    </span>
  );
}
