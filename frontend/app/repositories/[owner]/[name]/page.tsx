import type { Metadata } from "next";

import { AnalysisProgress } from "@/components/analysis-progress";
import { ProjectModelWorkspace } from "@/components/project-model-workspace";
import { getProjectModel, submitRepository } from "@/lib/api/analysis-jobs";

interface RepositoryPageProps {
  params: Promise<{ owner: string; name: string }>;
  searchParams: Promise<{ thread?: string }>;
}

export async function generateMetadata({
  params,
}: RepositoryPageProps): Promise<Metadata> {
  const { owner, name } = await params;
  return { title: `${owner}/${name}` };
}

export default async function RepositoryPage({
  params,
  searchParams,
}: RepositoryPageProps) {
  const { owner, name } = await params;
  const { thread } = await searchParams;
  const repositoryUrl = `https://github.com/${encodeURIComponent(owner)}/${encodeURIComponent(name)}`;
  const submission = await submitRepository(repositoryUrl);

  if (submission.job.status !== "completed") {
    return <AnalysisProgress initialJob={submission.job} />;
  }

  const model = await getProjectModel(submission.repository.id);
  return (
    <ProjectModelWorkspace
      submission={submission}
      model={model}
      initialThreadId={thread}
    />
  );
}
