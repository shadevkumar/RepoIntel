# ElevenLabs local voice setup

RepoIntel keeps ElevenLabs at the voice boundary. ElevenLabs handles microphone transport,
transcription, turn-taking, interruption, and speech. Repository investigation remains in the
existing FastAPI, Celery, LangGraph, and Gemini workflow.

## 1. Expose only the custom-LLM endpoint

ElevenLabs calls the custom LLM from its servers, so a local FastAPI process needs a temporary
HTTPS tunnel for live development. Point the tunnel at `http://127.0.0.1:8000`, then configure the
agent's Custom LLM URL as:

```text
https://<temporary-tunnel-host>/v1/chat/completions
```

The compatibility endpoint is provider-authenticated and hidden from RepoIntel's public OpenAPI
schema. Do not expose PostgreSQL, Redis, Celery, or the repository checkout.

## 2. Configure a private ElevenLabs agent

Use these agent settings:

- Authentication required; the browser receives a short-lived signed WebSocket URL from FastAPI.
- Custom LLM using the Chat Completions protocol and the tunnel URL above.
- API-key authentication whose bearer value exactly matches
  `REPOINTEL_VOICE_LLM_BEARER_TOKEN`.
- Allow the `custom_llm_extra_body` conversation override. RepoIntel places an opaque, expiring
  thread binding there; it contains no provider secret or repository content.
- Interruption enabled, medium turn eagerness, and the soft timeout enabled for long repository
  investigations.
- Audio saving disabled and retention minimized for development.
- No ElevenLabs knowledge base, MCP server, webhook repository tool, or second intelligence path.

The custom adapter returns a short buffer sentence while the durable investigation runs, then
streams a markdown-free spoken projection of the same verified answer shown in the UI.

## 3. Fill the local backend environment

Set these existing blank entries in `backend/.env`:

```dotenv
ELEVENLABS_API_KEY=<workspace API key>
REPOINTEL_ELEVENLABS_AGENT_ID=<private agent id beginning with agent_>
REPOINTEL_VOICE_LLM_BEARER_TOKEN=<new random provider-only secret>
```

Generate the bearer token independently; do not reuse the ElevenLabs API key. Restart the backend
after changing the file:

```bash
/Applications/hun.app/Contents/Resources/hun restart repointel:backend
```

## 4. Live smoke test

Run one short conversation only after the tunnel and private agent are configured:

1. Open an already analyzed repository and expand the Repository investigator.
2. Confirm the voice control reports that it is available.
3. Read the AI/audio disclosure and allow microphone access.
4. Ask one architecture question.
5. Confirm the spoken answer matches the persisted rich answer and that the visual focus changes.
6. Interrupt once, then confirm the durable investigation remains valid in conversation history.
7. End the session and remove the temporary tunnel.

Normal automated tests mock ElevenLabs and never spend voice or Gemini credits.

References: [ElevenLabs custom LLM](https://elevenlabs.io/docs/eleven-agents/customization/llm/custom-llm),
[React SDK and private sessions](https://elevenlabs.io/docs/eleven-agents/libraries/react), and
[agent authentication](https://elevenlabs.io/docs/eleven-agents/customization/authentication).
