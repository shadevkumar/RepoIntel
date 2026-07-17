import { z } from "zod";

const repositorySchema = z.object({
  owner: z.string(),
  name: z.string(),
  full_name: z.string(),
  url: z.url(),
  description: z.string().nullable(),
  default_branch: z.string(),
  primary_language: z.string().nullable(),
  is_private: z.boolean(),
  stars: z.number().int().nonnegative(),
  forks: z.number().int().nonnegative(),
  open_issues: z.number().int().nonnegative(),
  license_name: z.string().nullable(),
  topics: z.array(z.string()),
  last_pushed_at: z.string().nullable(),
});

const commitSchema = z.object({
  sha: z.string(),
  short_sha: z.string(),
  message: z.string(),
  author_name: z.string(),
  authored_at: z.string().nullable(),
  url: z.url(),
});

const pullRequestSchema = z.object({
  number: z.number().int().positive(),
  title: z.string(),
  state: z.string(),
  is_draft: z.boolean(),
  author_login: z.string(),
  updated_at: z.string(),
  merged_at: z.string().nullable(),
  url: z.url(),
});

const issueSchema = z.object({
  number: z.number().int().positive(),
  title: z.string(),
  state: z.string(),
  author_login: z.string(),
  updated_at: z.string(),
  closed_at: z.string().nullable(),
  labels: z.array(z.string()),
  url: z.url(),
});

const contributorSchema = z.object({
  login: z.string(),
  contributions: z.number().int().nonnegative(),
  avatar_url: z.url(),
  profile_url: z.url(),
});

const fileNodeSchema = z.object({
  id: z.string(),
  path: z.string(),
  name: z.string(),
  kind: z.enum(["file", "directory"]),
  parent_id: z.string().nullable(),
  size: z.number().int().nonnegative().nullable(),
  extension: z.string().nullable(),
  github_url: z.url(),
});

const evidenceSchema = z.object({
  kind: z.enum([
    "repository",
    "commit",
    "pull_request",
    "issue",
    "contributor",
    "file",
  ]),
  label: z.string(),
  url: z.url(),
});

const architectureModuleSchema = z.object({
  id: z.string(),
  name: z.string(),
  category: z.string(),
  responsibility: z.string(),
  paths: z.array(z.string()),
  depends_on: z.array(z.string()),
  evidence_paths: z.array(z.string()),
  workspace_id: z.string().nullable(),
});

const architectureWorkspaceSchema = z.object({
  id: z.string(),
  name: z.string(),
  path: z.string(),
  kind: z.string(),
  responsibility: z.string(),
  technologies: z.array(z.string()),
  depends_on: z.array(z.string()),
  evidence_paths: z.array(z.string()),
});

const architectureConnectionSchema = z.object({
  source_id: z.string(),
  target_id: z.string(),
  label: z.string(),
  kind: z.string(),
  evidence_paths: z.array(z.string()),
});

const architectureLayerSchema = z.object({
  id: z.string(),
  name: z.string(),
  responsibility: z.string(),
  module_ids: z.array(z.string()),
  evidence_paths: z.array(z.string()),
});

export const repositoryAnalysisSchema = z.object({
  generated_at: z.string(),
  repository: repositorySchema,
  commits: z.array(commitSchema),
  pull_requests: z.array(pullRequestSchema),
  issues: z.array(issueSchema),
  contributors: z.array(contributorSchema),
  structure: z.object({
    files: z.array(fileNodeSchema),
    file_count: z.number().int().nonnegative(),
    directory_count: z.number().int().nonnegative(),
    languages: z.array(
      z.object({
        name: z.string(),
        bytes: z.number().int().nonnegative(),
        percentage: z.number().nonnegative(),
      }),
    ),
    truncated: z.boolean(),
  }),
  briefing: z.object({
    headline: z.string(),
    summary: z.string(),
    highlights: z.array(z.string()),
    attention_items: z.array(z.string()),
    suggested_starting_points: z.array(z.string()),
    evidence: z.array(evidenceSchema),
  }),
  understanding: z.object({
    method: z.enum(["source_graph", "source_graph_and_ai"]),
    purpose: z.string(),
    system_shape: z.string(),
    stack: z.array(z.string()),
    workspaces: z.array(architectureWorkspaceSchema),
    connections: z.array(architectureConnectionSchema),
    layers: z.array(architectureLayerSchema),
    modules: z.array(architectureModuleSchema),
    critical_flows: z.array(
      z.object({
        id: z.string(),
        name: z.string(),
        summary: z.string(),
        steps: z.array(
          z.object({
            order: z.number().int().positive(),
            label: z.string(),
            description: z.string(),
            module_id: z.string().nullable(),
            workspace_id: z.string().nullable(),
            evidence_path: z.string(),
          }),
        ),
        signals: z.array(z.string()),
        evidence_paths: z.array(z.string()),
      }),
    ),
    entry_points: z.array(z.string()),
    onboarding_tour: z.array(
      z.object({
        order: z.number().int().positive(),
        title: z.string(),
        reason: z.string(),
        paths: z.array(z.string()),
      }),
    ),
    source_files_analyzed: z.number().int().nonnegative(),
    relationships_found: z.number().int().nonnegative(),
    limitations: z.array(z.string()),
  }),
});

export type RepositoryAnalysis = z.infer<typeof repositoryAnalysisSchema>;

export class RepoIntelApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "RepoIntelApiError";
  }
}

const DEFAULT_API_URL = "http://127.0.0.1:8000";

export async function analyzeRepository(
  repositoryUrl: string,
  signal?: AbortSignal,
): Promise<RepositoryAnalysis> {
  const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? DEFAULT_API_URL;
  const response = await fetch(`${apiUrl}/api/v1/repositories/analyze`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ repository_url: repositoryUrl }),
    cache: "no-store",
    signal,
  });

  if (!response.ok) {
    const body: unknown = await response.json().catch(() => null);
    const detail =
      body &&
      typeof body === "object" &&
      "detail" in body &&
      typeof body.detail === "string"
        ? body.detail
        : "RepoIntel could not analyze this repository.";
    throw new RepoIntelApiError(detail, response.status);
  }

  return repositoryAnalysisSchema.parse(await response.json());
}
