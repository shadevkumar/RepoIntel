import json

import httpx
import pytest
import respx

from repointel_api.domain.repository import ProjectUnderstanding
from repointel_api.services.ai.groq import GroqUnderstandingEnricher
from repointel_api.services.source_analysis import SourceDocument, analyze_source


def _base_understanding() -> tuple[list[SourceDocument], ProjectUnderstanding]:
    documents = [
        SourceDocument(
            path="README.md",
            content="# Atlas\n\nAtlas helps teams understand unfamiliar codebases quickly.",
        ),
        SourceDocument(path="app/page.tsx", content="export default function Page() {}"),
    ]
    return documents, analyze_source(documents, repository_description=None)


@pytest.mark.asyncio
@respx.mock
async def test_groq_enrichment_accepts_supported_claims_and_transport_metadata() -> None:
    documents, understanding_value = _base_understanding()
    understanding = understanding_value
    first_module = understanding.modules[0]
    expected_purpose = "Atlas gives engineering teams a fast map of unfamiliar code."
    expected_responsibility = "Introduces engineers to the repository understanding flow."
    narrative = {
        "purpose": {
            "text": expected_purpose,
            "evidence_paths": ["README.md"],
        },
        "system_shape": {
            "text": "A compact experience layer sits on the project foundation.",
            "evidence_paths": ["app/page.tsx"],
        },
        "modules": [
            {
                "module_id": first_module.id,
                "responsibility": expected_responsibility,
                "evidence_paths": [first_module.evidence_paths[0]],
            }
        ],
        "flows": [],
    }
    respx.post("https://api.groq.com/openai/v1/chat/completions").mock(
        return_value=httpx.Response(
            200,
            json={
                "id": "chatcmpl-test",
                "object": "chat.completion",
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": json.dumps(narrative)},
                    }
                ],
                "usage": {"total_tokens": 100},
            },
        )
    )

    async with httpx.AsyncClient() as client:
        result = await GroqUnderstandingEnricher(
            client,
            api_key="test-key",
            model="test-model",
        ).enrich(understanding, documents)

    assert result.method == "source_graph_and_ai"
    assert result.purpose == expected_purpose
    assert result.modules[0].responsibility == expected_responsibility


@pytest.mark.asyncio
@respx.mock
async def test_groq_enrichment_falls_back_when_the_provider_fails() -> None:
    documents, understanding_value = _base_understanding()
    understanding = understanding_value
    respx.post("https://api.groq.com/openai/v1/chat/completions").mock(
        return_value=httpx.Response(429, json={"error": {"message": "rate limited"}})
    )

    async with httpx.AsyncClient() as client:
        result = await GroqUnderstandingEnricher(
            client,
            api_key="test-key",
            model="test-model",
        ).enrich(understanding, documents)

    assert result is understanding
    assert result.method == "source_graph"
