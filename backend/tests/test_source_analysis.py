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


def test_source_selection_balances_turborepo_workspaces_and_keeps_large_entry_points() -> None:
    tree = [
        GitHubTreeItemDto(path=f"apps/web/src/components/card-{index}.tsx", type="blob", size=500)
        for index in range(MAX_SOURCE_FILES + 20)
    ]
    tree.extend(
        [
            GitHubTreeItemDto(path="apps/web/package.json", type="blob", size=500),
            GitHubTreeItemDto(
                path="apps/web/src/routes/room.$roomCode.tsx",
                type="blob",
                size=250_000,
            ),
            GitHubTreeItemDto(path="apps/server/package.json", type="blob", size=500),
            GitHubTreeItemDto(path="apps/server/src/index.ts", type="blob", size=40_000),
            GitHubTreeItemDto(path="packages/game/package.json", type="blob", size=500),
            GitHubTreeItemDto(path="packages/game/src/index.ts", type="blob", size=500),
            GitHubTreeItemDto(path="packages/game/src/engine.ts", type="blob", size=500),
        ]
    )

    selected = select_source_paths(tree)

    assert "apps/web/src/routes/room.$roomCode.tsx" in selected
    assert "apps/server/src/index.ts" in selected
    assert "packages/game/src/engine.ts" in selected


def test_turborepo_analysis_maps_apps_packages_and_runtime_feature_flows() -> None:
    documents = [
        SourceDocument(
            path="apps/web/package.json",
            content=(
                '{"name":"web","dependencies":'
                '{"@workspace/game":"workspace:*","socket.io-client":"^4"}}'
            ),
        ),
        SourceDocument(
            path="apps/server/package.json",
            content=(
                '{"name":"server","dependencies":'
                '{"@workspace/game":"workspace:*","socket.io":"^4"}}'
            ),
        ),
        SourceDocument(
            path="packages/game/package.json",
            content='{"name":"@workspace/game"}',
        ),
        SourceDocument(
            path="apps/web/src/routes/room.$roomCode.tsx",
            content=(
                'import type { RoomSnapshot } from "@workspace/game"; '
                'socket.emit("room:join", input, ack); '
                'socket.emit("game:playCards", input, ack);'
            ),
        ),
        SourceDocument(
            path="apps/server/src/index.ts",
            content=(
                'import type { RoomSnapshot } from "@workspace/game"; '
                'import { RoomManager } from "./room-manager"; '
                'socket.on("room:join", handler); '
                'socket.on("game:playCards", handler);'
            ),
        ),
        SourceDocument(
            path="apps/server/src/room-manager.ts",
            content='import { playCards } from "@workspace/game";',
        ),
        SourceDocument(
            path="packages/game/src/index.ts",
            content='export { playCards } from "./engine";',
        ),
        SourceDocument(
            path="packages/game/src/engine.ts", content="export function playCards() {}"
        ),
    ]

    result = analyze_source(documents, repository_description="A realtime game.")

    assert [(workspace.name, workspace.kind) for workspace in result.workspaces] == [
        ("Web", "Application"),
        ("Server", "Service"),
        ("Game", "Shared package"),
    ]
    assert any(
        connection.source_id == "workspace-apps-web"
        and connection.target_id == "workspace-apps-server"
        and connection.kind == "runtime"
        for connection in result.connections
    )
    assert {flow.name for flow in result.critical_flows} == {
        "Gameplay command flow",
        "Room lifecycle flow",
    }
    assert all(len(flow.steps) >= 3 for flow in result.critical_flows)
    assert any(
        step.evidence_path == "apps/server/src/index.ts"
        for flow in result.critical_flows
        for step in flow.steps
    )
