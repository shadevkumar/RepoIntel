"use client";

import { useEffect, useRef, useState } from "react";
import { ConversationProvider, useConversation } from "@elevenlabs/react";
import { Mic, MicOff, PhoneOff, ShieldCheck, Volume2 } from "lucide-react";

import {
  createVoiceSession,
  getInvestigationHistory,
  getVoiceAvailability,
  investigationEventsUrl,
} from "@/lib/api/investigations";

export function VoiceInvestigator({
  ensureThread,
  synchronizeResponse,
}: {
  ensureThread: () => Promise<string>;
  synchronizeResponse: (threadId: string) => Promise<void>;
}) {
  return (
    <ConversationProvider>
      <VoiceInvestigatorControls
        ensureThread={ensureThread}
        synchronizeResponse={synchronizeResponse}
      />
    </ConversationProvider>
  );
}

function VoiceInvestigatorControls({
  ensureThread,
  synchronizeResponse,
}: {
  ensureThread: () => Promise<string>;
  synchronizeResponse: (threadId: string) => Promise<void>;
}) {
  const [disclosureOpen, setDisclosureOpen] = useState(false);
  const [disclosureAccepted, setDisclosureAccepted] = useState(false);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [available, setAvailable] = useState<boolean | null>(null);
  const [investigationStage, setInvestigationStage] = useState<string | null>(
    null,
  );
  const activeThread = useRef<string | null>(null);
  const voiceEvents = useRef<EventSource | null>(null);
  const knownResponseIds = useRef(new Set<string>());
  const syncInFlight = useRef(false);
  const syncPending = useRef(false);
  const conversation = useConversation({
    onError: (message) => setError(message),
    onDisconnect: () => {
      voiceEvents.current?.close();
      voiceEvents.current = null;
      activeThread.current = null;
      setInvestigationStage(null);
      setStarting(false);
    },
  });

  useEffect(() => {
    let cancelled = false;
    void getVoiceAvailability()
      .then((configured) => {
        if (!cancelled) setAvailable(configured);
      })
      .catch(() => {
        if (!cancelled) setAvailable(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(
    () => () => {
      voiceEvents.current?.close();
    },
    [],
  );

  async function watchVoiceInvestigation(threadId: string) {
    const history = await getInvestigationHistory(threadId);
    knownResponseIds.current = new Set(
      history.responses.map((response) => response.response_id),
    );
    voiceEvents.current?.close();
    const events = new EventSource(
      investigationEventsUrl(
        `/api/v1/investigations/${threadId}/events?after=0&wait_for_activity=true`,
      ),
    );
    voiceEvents.current = events;

    events.addEventListener("response.status", (event) => {
      const data: unknown = JSON.parse((event as MessageEvent).data);
      if (!data || typeof data !== "object" || !("response_id" in data)) return;
      const responseId = data.response_id;
      if (
        typeof responseId !== "string" ||
        knownResponseIds.current.has(responseId)
      )
        return;
      if ("stage" in data && typeof data.stage === "string") {
        setInvestigationStage(data.stage);
      }
    });
    events.addEventListener("response.completed", (event) => {
      const data: unknown = JSON.parse((event as MessageEvent).data);
      if (!data || typeof data !== "object" || !("response_id" in data)) return;
      const responseId = data.response_id;
      if (
        typeof responseId !== "string" ||
        knownResponseIds.current.has(responseId)
      )
        return;
      knownResponseIds.current.add(responseId);
      setInvestigationStage("Answer and architecture synchronized");
      void synchronizeLatestResponse(threadId);
    });
    events.addEventListener("response.failed", (event) => {
      const data: unknown = JSON.parse((event as MessageEvent).data);
      if (!data || typeof data !== "object" || !("response_id" in data)) return;
      const responseId = data.response_id;
      if (
        typeof responseId !== "string" ||
        knownResponseIds.current.has(responseId)
      )
        return;
      knownResponseIds.current.add(responseId);
      setInvestigationStage(null);
      setError(
        "The repository investigation could not produce a verified answer.",
      );
    });
  }

  async function synchronizeLatestResponse(threadId: string) {
    if (syncInFlight.current) {
      syncPending.current = true;
      return;
    }
    syncInFlight.current = true;
    try {
      await synchronizeResponse(threadId);
    } finally {
      syncInFlight.current = false;
      if (syncPending.current) {
        syncPending.current = false;
        void synchronizeLatestResponse(threadId);
      }
    }
  }

  async function startVoice(consentGranted = disclosureAccepted) {
    if (!consentGranted) {
      setDisclosureOpen(true);
      return;
    }
    if (!available) return;
    setDisclosureOpen(false);
    setStarting(true);
    setError(null);
    try {
      const threadId = await ensureThread();
      const session = await createVoiceSession(threadId);
      const permission = await navigator.mediaDevices.getUserMedia({
        audio: true,
      });
      permission.getTracks().forEach((track) => track.stop());
      activeThread.current = threadId;
      await watchVoiceInvestigation(threadId);
      await conversation.startSession({
        signedUrl: session.signed_url,
        connectionType: "websocket",
        customLlmExtraBody: {
          repointel_voice_context: session.voice_context_token,
        },
      });
      setStarting(false);
    } catch (caught) {
      voiceEvents.current?.close();
      voiceEvents.current = null;
      activeThread.current = null;
      setInvestigationStage(null);
      setStarting(false);
      setError(
        caught instanceof Error
          ? caught.message
          : "The private voice session could not start.",
      );
    }
  }

  const connected = conversation.status === "connected";
  const connecting = conversation.status === "connecting" || starting;

  return (
    <section className="voice-investigator" aria-label="Voice conversation">
      {disclosureOpen ? (
        <div className="voice-disclosure" role="alert">
          <ShieldCheck aria-hidden="true" />
          <div>
            <strong>Before the microphone starts</strong>
            <p>
              This is an AI voice conversation. Microphone audio is sent to
              ElevenLabs for transcription and spoken delivery. RepoIntel uses
              the same evidence-verified investigator as text; provider
              retention is controlled by the private agent configuration.
            </p>
            <div>
              <button type="button" onClick={() => setDisclosureOpen(false)}>
                Not now
              </button>
              <button
                type="button"
                onClick={() => {
                  setDisclosureAccepted(true);
                  void startVoice(true);
                }}
              >
                I understand, start voice
              </button>
            </div>
          </div>
        </div>
      ) : null}

      <div className="voice-controls">
        <div>
          <Volume2 aria-hidden="true" />
          <span>
            {connected
              ? conversation.isSpeaking
                ? "RepoIntel is speaking"
                : (investigationStage ?? "Listening for your question")
              : connecting
                ? "Opening private voice session"
                : available === null
                  ? "Checking voice availability"
                  : available
                    ? "Talk through this architecture"
                    : "Voice setup needed"}
          </span>
        </div>
        {connected ? (
          <div>
            <button
              type="button"
              onClick={() => conversation.setMuted(!conversation.isMuted)}
              aria-label={
                conversation.isMuted ? "Unmute microphone" : "Mute microphone"
              }
            >
              {conversation.isMuted ? (
                <MicOff aria-hidden="true" />
              ) : (
                <Mic aria-hidden="true" />
              )}
            </button>
            <button
              type="button"
              onClick={() => conversation.endSession()}
              aria-label="End voice conversation"
            >
              <PhoneOff aria-hidden="true" />
            </button>
          </div>
        ) : (
          <button
            type="button"
            onClick={() => void startVoice()}
            disabled={connecting || available !== true}
          >
            <Mic aria-hidden="true" />
            {connecting
              ? "Connecting"
              : available === null
                ? "Checking"
                : available === false
                  ? "Setup required"
                  : "Start voice"}
          </button>
        )}
      </div>
      {error ? <p className="voice-error">{error}</p> : null}
    </section>
  );
}
