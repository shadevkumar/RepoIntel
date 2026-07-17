from repointel_api.services.github.dto import GitHubTreeItemDto
from repointel_api.services.source_analysis import (
    MAX_SOURCE_FILES,
    SourceDocument,
    analyze_source,
    select_source_paths,
)


def test_source_selection_is_bounded_balanced_and_excludes_non_product_files() -> None:
    tree = [
        GitHubTreeItemDto(path=f"app/route-{index}/page.tsx", type="blob", size=500)
        for index in range(MAX_SOURCE_FILES + 30)
    ]
    tree.extend(
        [
            GitHubTreeItemDto(path="README.md", type="blob", size=500),
            GitHubTreeItemDto(path="lib/resume/actions.ts", type="blob", size=500),
            GitHubTreeItemDto(path="lib/job/service.ts", type="blob", size=500),
            GitHubTreeItemDto(path="components/__tests__/resume.test.tsx", type="blob", size=500),
            GitHubTreeItemDto(path="public/logo.svg", type="blob", size=500),
            GitHubTreeItemDto(path=".env", type="blob", size=500),
        ]
    )

    selected = select_source_paths(tree)

    assert len(selected) == MAX_SOURCE_FILES
    assert "README.md" in selected
    assert "lib/resume/actions.ts" in selected
    assert "lib/job/service.ts" in selected
    assert "components/__tests__/resume.test.tsx" not in selected
    assert "public/logo.svg" not in selected
    assert ".env" not in selected


def test_source_analysis_builds_layers_relationships_and_a_reading_path() -> None:
    documents = [
        SourceDocument(
            path="README.md",
            content=(
                "# Tailor\n\nTailor turns a job description into a focused resume for candidates."
            ),
        ),
        SourceDocument(
            path="package.json",
            content='{"dependencies":{"next":"16.0.0","react":"19.0.0"}}',
        ),
        SourceDocument(
            path="app/page.tsx",
            content='import { buildResume } from "@/lib/resume/actions";',
        ),
        SourceDocument(
            path="lib/resume/actions.ts",
            content='import { api } from "@/lib/config/api-client";',
        ),
        SourceDocument(path="lib/config/api-client.ts", content="export const api = {}"),
    ]

    result = analyze_source(documents, repository_description=None)

    assert result.purpose.startswith("Tailor turns a job description")
    assert result.stack == ["Next.js", "React"]
    assert [layer.name for layer in result.layers] == [
        "Experience",
        "Domain",
        "Integration",
        "Platform",
    ]
    assert result.relationships_found == 2
    assert result.critical_flows[0].summary == "Routes → Resume → Config"
    assert result.onboarding_tour[0].title == "Orient yourself"
