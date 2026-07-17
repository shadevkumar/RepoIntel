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
    .then((analysis) => ({ analysis, error: null }))
    .catch((error: unknown) => ({
      analysis: null,
      error:
        error instanceof RepoIntelApiError
          ? error.message
          : "RepoIntel could not load this repository.",
    }));

  if (!result.analysis) {
    return (
      <main className="repository-error-page grid-surface">
        <div>
          <AlertMark />
          <h1>Repository analysis failed.</h1>
          <p>{result.error}</p>
          <Link href="/">Try another repository</Link>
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
