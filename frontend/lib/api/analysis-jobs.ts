import { z } from "zod";

const repositorySchema = z.object({
  id: z.uuid(),
  owner: z.string(),
  name: z.string(),
  full_name: z.string(),
  public_url: z.url(),
  default_branch: z.string(),
  created_at: z.string(),
  updated_at: z.string(),
});

export const analysisJobSchema = z.object({
  id: z.uuid(),
  repository_id: z.uuid(),
  snapshot_id: z.uuid().nullable(),
  job_type: z.enum(["baseline", "investigation", "incremental_update"]),
  status: z.enum([
    "queued",
    "acquiring",
    "indexing",
    "investigating",
    "verifying",
    "persisting",
    "completed",
    "failed",
    "cancelled",
  ]),
  stage: z.string(),
  progress: z.number().int().min(0).max(100),
  attempt_count: z.number().int().nonnegative(),
  error_code: z.string().nullable(),
  error_message: z.string().nullable(),
  created_at: z.string(),
  updated_at: z.string(),
});

const evidenceSchema = z.object({
  path: z.string(),
  start_line: z.number().int().positive(),
  end_line: z.number().int().positive(),
  reason: z.string(),
});

const entitySchema = z.object({
  id: z.string(),
  name: z.string(),
  entity_type: z.string(),
  responsibility: z.string(),
  evidence: z.array(evidenceSchema),
  confidence: z.number().min(0).max(1),
  uncertainty: z.string().nullable(),
});

const diagramSpecSchema = z.object({
  id: z.string(),
  title: z.string(),
  description: z.string(),
  nodes: z.array(
    z.object({
      id: z.string(),
      label: z.string(),
      node_type: z.string(),
      responsibility: z.string(),
      entity_ids: z.array(z.string()),
    }),
  ),
  edges: z.array(
    z.object({
      id: z.string(),
      source_node_id: z.string(),
      target_node_id: z.string(),
      label: z.string(),
      explanation: z.string(),
      relationship_ids: z.array(z.string()),
    }),
  ),
});

export const projectModelSchema = z.object({
  snapshot_id: z.uuid(),
  schema_version: z.string(),
  graph_version: z.string(),
  prompt_version: z.string(),
  verified: z.boolean(),
  summary: z.string(),
  entities: z.array(entitySchema),
  relationships: z.array(
    z.object({
      id: z.string(),
      source_entity_id: z.string(),
      target_entity_id: z.string(),
      relationship_type: z.string(),
      explanation: z.string(),
      evidence: z.array(evidenceSchema),
      confidence: z.number().min(0).max(1),
      uncertainty: z.string().nullable(),
    }),
  ),
  flows: z.array(
    z.object({
      id: z.string(),
      name: z.string(),
      purpose: z.string(),
      confidence: z.number().min(0).max(1),
      steps: z.array(
        z.object({
          order: z.number().int().positive(),
          entity_id: z.string().nullable(),
          title: z.string(),
          explanation: z.string(),
          evidence: z.array(evidenceSchema),
        }),
      ),
    }),
  ),
  architecture_diagrams: z.array(diagramSpecSchema),
  uncertainties: z.array(z.string()),
  verification_notes: z.array(z.string()),
  usage: z.array(
    z.object({
      model: z.string(),
      input_tokens: z.number().int().nonnegative(),
      output_tokens: z.number().int().nonnegative(),
      cached_tokens: z.number().int().nonnegative(),
      latency_ms: z.number().int().nonnegative(),
    }),
  ),
});

const submissionSchema = z.object({
  repository: repositorySchema,
  job: analysisJobSchema,
  reused: z.boolean(),
});

export type AnalysisJob = z.infer<typeof analysisJobSchema>;
export type ProjectModel = z.infer<typeof projectModelSchema>;
export type DiagramSpec = z.infer<typeof diagramSpecSchema>;
export type RepositorySubmission = z.infer<typeof submissionSchema>;

const projectTimelineSchema = z.object({
  repository_id: z.uuid(),
  snapshots: z.array(
    z.object({
      snapshot_id: z.uuid(),
      commit_sha: z.string().min(40),
      branch: z.string(),
      created_at: z.string(),
      model: projectModelSchema,
    }),
  ),
});

const projectModelComparisonSchema = z.object({
  repository_id: z.uuid(),
  base_snapshot_id: z.uuid(),
  target_snapshot_id: z.uuid(),
  base_commit_sha: z.string(),
  target_commit_sha: z.string(),
  changes: z.array(
    z.object({
      element_kind: z.enum(["entity", "relationship", "flow"]),
      change_kind: z.enum([
        "newly_represented",
        "no_longer_represented",
        "modified",
      ]),
      element_id: z.string(),
      label: z.string(),
      changed_fields: z.array(z.string()),
      explanation: z.string(),
    }),
  ),
});

export type ProjectTimeline = z.infer<typeof projectTimelineSchema>;
export type ProjectModelComparison = z.infer<
  typeof projectModelComparisonSchema
>;

const DEFAULT_API_URL = "http://127.0.0.1:8000";

export function apiUrl(path: string): string {
  return `${process.env.NEXT_PUBLIC_API_URL ?? DEFAULT_API_URL}${path}`;
}

async function apiRequest<T>(
  path: string,
  schema: z.ZodType<T>,
  init?: RequestInit,
): Promise<T> {
  const response = await fetch(apiUrl(path), { cache: "no-store", ...init });
  if (!response.ok) {
    const body: unknown = await response.json().catch(() => null);
    const detail =
      body &&
      typeof body === "object" &&
      "detail" in body &&
      typeof body.detail === "string"
        ? body.detail
        : "RepoIntel could not complete this request.";
    throw new Error(detail);
  }
  return schema.parse(await response.json());
}

export function submitRepository(
  repositoryUrl: string,
): Promise<RepositorySubmission> {
  return apiRequest("/api/v1/repositories", submissionSchema, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ repository_url: repositoryUrl }),
  });
}

export function getAnalysisJob(jobId: string): Promise<AnalysisJob> {
  return apiRequest(`/api/v1/analysis-jobs/${jobId}`, analysisJobSchema);
}

export function retryAnalysisJob(jobId: string): Promise<AnalysisJob> {
  return apiRequest(`/api/v1/analysis-jobs/${jobId}/retry`, analysisJobSchema, {
    method: "POST",
  });
}

export function getProjectModel(repositoryId: string): Promise<ProjectModel> {
  return apiRequest(
    `/api/v1/repositories/${repositoryId}/project-model`,
    projectModelSchema,
  );
}

export function getProjectTimeline(
  repositoryId: string,
): Promise<ProjectTimeline> {
  return apiRequest(
    `/api/v1/repositories/${repositoryId}/timeline`,
    projectTimelineSchema,
  );
}

export function getLatestProjectChanges(
  repositoryId: string,
): Promise<ProjectModelComparison> {
  return apiRequest(
    `/api/v1/repositories/${repositoryId}/changes`,
    projectModelComparisonSchema,
  );
}

export function refreshRepository(repositoryId: string): Promise<AnalysisJob> {
  return apiRequest(
    `/api/v1/repositories/${repositoryId}/refresh`,
    analysisJobSchema,
    { method: "POST" },
  );
}
