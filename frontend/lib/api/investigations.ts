import { z } from "zod";

import { apiUrl } from "@/lib/api/analysis-jobs";

const usageSchema = z.object({
  model: z.string(),
  input_tokens: z.number().int().nonnegative(),
  output_tokens: z.number().int().nonnegative(),
  cached_tokens: z.number().int().nonnegative(),
  latency_ms: z.number().int().nonnegative(),
});

export const investigationResponseSchema = z.object({
  response_id: z.uuid(),
  thread_id: z.uuid(),
  answer: z.string(),
  claims: z.array(
    z.object({
      id: z.string(),
      text: z.string(),
      confidence: z.number().min(0).max(1),
      evidence_ids: z.array(z.string()),
    }),
  ),
  evidence: z.array(
    z.object({
      id: z.string(),
      path: z.string(),
      start_line: z.number().int().positive(),
      end_line: z.number().int().positive(),
      reason: z.string(),
    }),
  ),
  visual_scene: z.object({
    entity_ids: z.array(z.string()),
    relationship_ids: z.array(z.string()),
    flow_ids: z.array(z.string()),
    focus_entity_id: z.string().nullable().optional(),
  }),
  ui_actions: z.array(
    z.object({
      type: z.enum([
        "focus_node",
        "highlight_path",
        "expand_group",
        "open_evidence",
        "show_flow",
        "mark_uncertainty",
      ]),
      entity_ids: z.array(z.string()),
      flow_id: z.string().nullable().optional(),
      evidence_id: z.string().nullable().optional(),
      explanation: z.string().nullable().optional(),
    }),
  ),
  uncertainties: z.array(z.string()),
  suggested_questions: z.array(z.string()),
  usage: z.array(usageSchema),
  created_at: z.string(),
});

const threadSchema = z.object({
  thread_id: z.uuid(),
  repository_id: z.uuid(),
  snapshot_id: z.uuid(),
  title: z.string(),
  created_at: z.string(),
  updated_at: z.string(),
});

const queuedResponseSchema = z.object({
  thread_id: z.uuid(),
  message_id: z.uuid(),
  response_id: z.uuid(),
  status: z.enum([
    "queued",
    "investigating",
    "verifying",
    "completed",
    "failed",
  ]),
  events_url: z.string(),
});

const investigationHistorySchema = z.object({
  thread: threadSchema,
  messages: z.array(
    z.object({
      message_id: z.uuid(),
      role: z.enum(["user", "assistant"]),
      text: z.string(),
      created_at: z.string(),
    }),
  ),
  responses: z.array(
    z.object({
      response_id: z.uuid(),
      message_id: z.uuid(),
      status: z.enum([
        "queued",
        "investigating",
        "verifying",
        "completed",
        "failed",
      ]),
      response: investigationResponseSchema.nullable(),
      error: z.object({ code: z.string(), message: z.string() }).nullable(),
      created_at: z.string(),
      updated_at: z.string(),
    }),
  ),
});

const voiceSessionSchema = z.object({
  signed_url: z.url(),
  voice_context_token: z.string().min(1),
  expires_at: z.string(),
});

const voiceAvailabilitySchema = z.object({ available: z.boolean() });

export type InvestigationResponse = z.infer<typeof investigationResponseSchema>;
export type InvestigationThread = z.infer<typeof threadSchema>;
export type QueuedInvestigationResponse = z.infer<typeof queuedResponseSchema>;
export type InvestigationHistory = z.infer<typeof investigationHistorySchema>;
export type VoiceSession = z.infer<typeof voiceSessionSchema>;

export async function createInvestigationThread(
  repositoryId: string,
): Promise<InvestigationThread> {
  return request(
    `/api/v1/repositories/${repositoryId}/investigations`,
    threadSchema,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({}),
    },
  );
}

export async function askInvestigationQuestion(
  threadId: string,
  text: string,
  clientMessageId: string,
): Promise<QueuedInvestigationResponse> {
  return request(
    `/api/v1/investigations/${threadId}/messages`,
    queuedResponseSchema,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, client_message_id: clientMessageId }),
    },
  );
}

export async function getInvestigationHistory(
  threadId: string,
): Promise<InvestigationHistory> {
  return request(
    `/api/v1/investigations/${threadId}`,
    investigationHistorySchema,
  );
}

export async function createVoiceSession(
  threadId: string,
): Promise<VoiceSession> {
  return request("/api/v1/voice/sessions", voiceSessionSchema, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ thread_id: threadId }),
  });
}

export async function getVoiceAvailability(): Promise<boolean> {
  const result = await request(
    "/api/v1/voice/configuration",
    voiceAvailabilitySchema,
  );
  return result.available;
}

export function investigationEventsUrl(path: string): string {
  return path.startsWith("http") ? path : apiUrl(path);
}

async function request<T>(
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
        : "RepoIntel could not complete this investigation.";
    throw new Error(detail);
  }
  return schema.parse(await response.json());
}
