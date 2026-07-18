"use client";

import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { ArrowUpRight, ChevronDown, Send, Sparkles } from "lucide-react";
import type { Route } from "next";
import { usePathname, useRouter } from "next/navigation";

import { useVisualFocus } from "@/components/visual-focus-provider";
import { VoiceInvestigator } from "@/components/voice-investigator";
import type { ProjectModel } from "@/lib/api/analysis-jobs";
import {
  askInvestigationQuestion,
  createInvestigationThread,
  getInvestigationHistory,
  investigationEventsUrl,
  investigationResponseSchema,
  type InvestigationHistory,
  type InvestigationResponse,
} from "@/lib/api/investigations";

interface ConversationTurn {
  id: string;
  question: string;
  response: InvestigationResponse | null;
  status: string;
  error: string | null;
}

export function InvestigationPanel({
  repositoryId,
  repositoryUrl,
  branch,
  model,
  initialThreadId,
}: {
  repositoryId: string;
  repositoryUrl: string;
  branch: string;
  model: ProjectModel;
  initialThreadId?: string;
}) {
  const router = useRouter();
  const pathname = usePathname();
  const { setFocus } = useVisualFocus();
  const [threadId, setThreadId] = useState(initialThreadId ?? null);
  const [question, setQuestion] = useState("");
  const [turns, setTurns] = useState<ConversationTurn[]>([]);
  const [open, setOpen] = useState(Boolean(initialThreadId));
  const activeStream = useRef<EventSource | null>(null);
  const threadCreation = useRef<Promise<string> | null>(null);
  const listenRef = useRef<
    (eventsUrl: string, turnId: string, responseId: string) => void
  >(() => undefined);
  const busy = turns.some((turn) => !turn.response && !turn.error);

  const focusResponse = useCallback(
    (response: InvestigationResponse) => {
      const explanation =
        response.ui_actions.find((action) => action.explanation)?.explanation ??
        null;
      const entityIds = new Set(model.entities.map((entity) => entity.id));
      const relationshipIds = new Set(
        model.relationships.map((relationship) => relationship.id),
      );
      const flowIds = new Set(model.flows.map((flow) => flow.id));
      const focusEntityId = response.visual_scene.focus_entity_id;
      setFocus({
        entityIds: response.visual_scene.entity_ids.filter((id) =>
          entityIds.has(id),
        ),
        relationshipIds: response.visual_scene.relationship_ids.filter((id) =>
          relationshipIds.has(id),
        ),
        flowIds: response.visual_scene.flow_ids.filter((id) => flowIds.has(id)),
        focusEntityId:
          focusEntityId && entityIds.has(focusEntityId) ? focusEntityId : null,
        explanation,
      });
    },
    [model, setFocus],
  );

  const restoreHistory = useCallback(
    async (activeThreadId: string): Promise<InvestigationHistory> => {
      const history = await getInvestigationHistory(activeThreadId);
      const responses = new Map(
        history.responses.map((response) => [response.message_id, response]),
      );
      const restored = history.messages
        .filter((message) => message.role === "user")
        .map((message): ConversationTurn => {
          const result = responses.get(message.message_id);
          return {
            id: message.message_id,
            question: message.text,
            response: result?.response ?? null,
            status: result?.status ?? "Restored",
            error: result?.error?.message ?? null,
          };
        });
      setTurns(restored);
      const latestCompleted = [...history.responses]
        .reverse()
        .find((response) => response.response !== null)?.response;
      if (latestCompleted) focusResponse(latestCompleted);
      return history;
    },
    [focusResponse],
  );

  const ensureThread = useCallback(async (): Promise<string> => {
    if (threadId) return threadId;
    if (!threadCreation.current) {
      threadCreation.current = createInvestigationThread(repositoryId).then(
        (thread) => {
          setThreadId(thread.thread_id);
          router.replace(`${pathname}?thread=${thread.thread_id}` as Route, {
            scroll: false,
          });
          return thread.thread_id;
        },
      );
    }
    try {
      return await threadCreation.current;
    } finally {
      threadCreation.current = null;
    }
  }, [pathname, repositoryId, router, threadId]);

  const synchronizeVoiceResponse = useCallback(
    async (activeThreadId: string) => {
      await restoreHistory(activeThreadId);
    },
    [restoreHistory],
  );

  useEffect(() => () => activeStream.current?.close(), []);

  useEffect(() => {
    if (!initialThreadId) return;
    let cancelled = false;
    const loadHistory = window.setTimeout(() => {
      void restoreHistory(initialThreadId)
        .then((history) => {
          if (cancelled) return;
          const pending = history.responses.find(
            (response) =>
              response.status !== "completed" && response.status !== "failed",
          );
          if (pending) {
            listenRef.current(
              `/api/v1/investigations/${initialThreadId}/events?after=0`,
              pending.message_id,
              pending.response_id,
            );
          }
        })
        .catch((error: unknown) => {
          if (!cancelled) {
            setTurns([
              {
                id: initialThreadId,
                question: "Previous investigation",
                response: null,
                status: "Failed",
                error:
                  error instanceof Error
                    ? error.message
                    : "Conversation history is unavailable.",
              },
            ]);
          }
        });
    }, 0);
    return () => {
      cancelled = true;
      window.clearTimeout(loadHistory);
    };
  }, [initialThreadId, restoreHistory]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = question.trim();
    if (!text || busy) return;
    setQuestion("");
    setOpen(true);
    const turnId = crypto.randomUUID();
    setTurns((current) => [
      ...current,
      {
        id: turnId,
        question: text,
        response: null,
        status: "Preparing investigation",
        error: null,
      },
    ]);

    try {
      const activeThreadId = await ensureThread();
      const queued = await askInvestigationQuestion(
        activeThreadId,
        text,
        turnId,
      );
      listen(queued.events_url, turnId, queued.response_id);
    } catch (error) {
      failTurn(
        turnId,
        error instanceof Error
          ? error.message
          : "The investigation could not start.",
      );
    }
  }

  function listen(eventsUrl: string, turnId: string, responseId: string) {
    activeStream.current?.close();
    const events = new EventSource(investigationEventsUrl(eventsUrl));
    activeStream.current = events;
    events.addEventListener("response.status", (event) => {
      const data: unknown = JSON.parse((event as MessageEvent).data);
      if (isStatusEvent(data, responseId)) updateTurnStatus(turnId, data.stage);
    });
    events.addEventListener("response.completed", (event) => {
      const data: unknown = JSON.parse((event as MessageEvent).data);
      const candidate =
        data && typeof data === "object" && "response" in data
          ? data.response
          : data;
      const parsed = investigationResponseSchema.safeParse(candidate);
      if (!parsed.success || parsed.data.response_id !== responseId) return;
      completeTurn(turnId, parsed.data);
      events.close();
    });
    events.addEventListener("response.failed", (event) => {
      const data: unknown = JSON.parse((event as MessageEvent).data);
      const message =
        data &&
        typeof data === "object" &&
        "error" in data &&
        data.error &&
        typeof data.error === "object" &&
        "message" in data.error &&
        typeof data.error.message === "string"
          ? data.error.message
          : "The investigation stopped before producing a verified answer.";
      failTurn(turnId, message);
      events.close();
    });
    events.onerror = () => {
      updateTurnStatus(turnId, "Reconnecting to the persisted investigation");
    };
  }

  function completeTurn(turnId: string, response: InvestigationResponse) {
    setTurns((current) =>
      current.map((turn) =>
        turn.id === turnId ? { ...turn, response, status: "Completed" } : turn,
      ),
    );
    focusResponse(response);
    if (response.visual_scene.entity_ids.length) {
      document
        .querySelector("#architecture")
        ?.scrollIntoView({ behavior: "smooth" });
    }
  }

  function updateTurnStatus(turnId: string, status: string) {
    setTurns((current) =>
      current.map((turn) => (turn.id === turnId ? { ...turn, status } : turn)),
    );
  }

  function failTurn(turnId: string, error: string) {
    setTurns((current) =>
      current.map((turn) =>
        turn.id === turnId ? { ...turn, error, status: "Failed" } : turn,
      ),
    );
  }

  listenRef.current = listen;

  return (
    <aside
      className={`investigation-panel${open ? " is-open" : ""}`}
      aria-label="Ask RepoIntel"
    >
      {open ? (
        <header>
          <div>
            <Sparkles aria-hidden="true" />
            <span>Repository investigator</span>
          </div>
          <button
            type="button"
            onClick={() => setOpen(false)}
            aria-label="Collapse conversation"
          >
            <ChevronDown aria-hidden="true" />
          </button>
        </header>
      ) : null}
      {open && turns.length ? (
        <div className="investigation-turns" aria-live="polite">
          {turns.map((turn) => (
            <article key={turn.id}>
              <p className="investigation-question">{turn.question}</p>
              {turn.response ? (
                <div className="investigation-answer">
                  <p>{turn.response.answer}</p>
                  {turn.response.evidence.length ? (
                    <div className="investigation-evidence">
                      {turn.response.evidence.slice(0, 4).map((evidence) => (
                        <a
                          key={evidence.id}
                          href={sourceUrl(
                            repositoryUrl,
                            branch,
                            evidence.path,
                            evidence.start_line,
                          )}
                          target="_blank"
                          rel="noreferrer"
                        >
                          {evidence.path}:{evidence.start_line}
                          <ArrowUpRight aria-hidden="true" />
                        </a>
                      ))}
                    </div>
                  ) : null}
                  {turn.response.suggested_questions.length ? (
                    <div className="suggested-investigations">
                      {turn.response.suggested_questions
                        .slice(0, 3)
                        .map((suggestion) => (
                          <button
                            key={suggestion}
                            type="button"
                            onClick={() => setQuestion(suggestion)}
                          >
                            {suggestion}
                          </button>
                        ))}
                    </div>
                  ) : null}
                </div>
              ) : turn.error ? (
                <p className="investigation-error">{turn.error}</p>
              ) : (
                <p className="investigation-status">
                  <i aria-hidden="true" />
                  {turn.status}
                </p>
              )}
            </article>
          ))}
        </div>
      ) : null}
      {open ? (
        <VoiceInvestigator
          ensureThread={ensureThread}
          synchronizeResponse={synchronizeVoiceResponse}
        />
      ) : null}
      <form onSubmit={(event) => void submit(event)}>
        <label htmlFor="repository-question">
          Ask how a feature or system works
        </label>
        <div>
          <input
            id="repository-question"
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="Trace authentication from request to data…"
            disabled={busy}
          />
          <button
            type="submit"
            disabled={busy || !question.trim()}
            aria-label="Investigate question"
          >
            <Send aria-hidden="true" />
          </button>
        </div>
        {!open ? (
          <small>Answers cite source and focus the architecture.</small>
        ) : null}
      </form>
    </aside>
  );
}

function isStatusEvent(
  value: unknown,
  responseId: string,
): value is { response_id: string; stage: string } {
  return Boolean(
    value &&
    typeof value === "object" &&
    "response_id" in value &&
    value.response_id === responseId &&
    "stage" in value &&
    typeof value.stage === "string",
  );
}

function sourceUrl(
  repositoryUrl: string,
  branch: string,
  path: string,
  line: number,
): string {
  const encodedPath = path.split("/").map(encodeURIComponent).join("/");
  return `${repositoryUrl}/blob/${encodeURIComponent(branch)}/${encodedPath}#L${line}`;
}
