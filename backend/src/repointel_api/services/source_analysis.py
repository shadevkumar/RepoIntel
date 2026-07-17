import json
import re
from collections import Counter, defaultdict, deque
from dataclasses import dataclass
from pathlib import PurePosixPath

from repointel_api.domain.repository import (
    ArchitectureConnection,
    ArchitectureLayer,
    ArchitectureModule,
    ArchitectureWorkspace,
    CriticalFlow,
    CriticalFlowStep,
    OnboardingStep,
    ProjectUnderstanding,
    UnderstandingMethod,
)
from repointel_api.services.github.dto import GitHubTreeItemDto

MAX_SOURCE_FILES = 96
MAX_SOURCE_FILE_BYTES = 500_000
MAX_SOURCE_BYTES = 4_000_000

_SOURCE_EXTENSIONS = {
    ".c",
    ".cpp",
    ".cs",
    ".css",
    ".go",
    ".graphql",
    ".html",
    ".java",
    ".js",
    ".json",
    ".jsx",
    ".kt",
    ".md",
    ".php",
    ".prisma",
    ".py",
    ".rb",
    ".rs",
    ".scss",
    ".sql",
    ".svelte",
    ".swift",
    ".toml",
    ".ts",
    ".tsx",
    ".vue",
    ".yaml",
    ".yml",
}
_PRIORITY_NAMES = {
    "readme.md",
    "package.json",
    "pyproject.toml",
    "go.mod",
    "cargo.toml",
    "pom.xml",
    "dockerfile",
    "compose.yml",
    "compose.yaml",
    "docker-compose.yml",
    "next.config.js",
    "next.config.mjs",
    "next.config.ts",
    "vite.config.ts",
    "manage.py",
}
_EXCLUDED_SEGMENTS = {
    ".git",
    ".github",
    ".next",
    ".nuxt",
    ".venv",
    "assets",
    "build",
    "coverage",
    "dist",
    "fixtures",
    "generated",
    "images",
    "node_modules",
    "public",
    "snapshots",
    "static",
    "target",
    "tests",
    "test",
    "vendor",
}
_EXCLUDED_SUFFIXES = (
    ".lock",
    ".min.js",
    ".min.css",
    ".map",
    ".snap",
    ".svg",
)
_ENTRY_NAMES = {
    "app.py",
    "index.js",
    "index.ts",
    "layout.tsx",
    "main.go",
    "main.py",
    "main.rs",
    "manage.py",
    "page.tsx",
    "route.ts",
    "server.js",
    "server.ts",
}
_IMPORT_PATTERN = re.compile(
    r"(?:from\s+|import\s*(?:\([^)]*\)\s*from\s*)?|require\s*\(\s*)"
    r"['\"]([^'\"]+)['\"]"
)
_PYTHON_IMPORT_PATTERN = re.compile(r"^\s*(?:from|import)\s+([\w.]+)", re.MULTILINE)


@dataclass(frozen=True, slots=True)
class SourceDocument:
    path: str
    content: str


@dataclass(frozen=True, slots=True)
class _WorkspaceManifest:
    id: str
    name: str
    package_name: str
    path: str
    kind: str
    technologies: tuple[str, ...]
    internal_dependencies: tuple[str, ...]
    evidence_path: str


@dataclass(frozen=True, slots=True)
class _RuntimeConnection:
    source_module_id: str
    target_module_id: str
    source_workspace_id: str
    target_workspace_id: str
    feature: str
    signals: tuple[str, ...]
    evidence_paths: tuple[str, ...]


def select_source_paths(tree: list[GitHubTreeItemDto]) -> list[str]:
    """Choose a bounded, architecture-oriented source sample from a repository tree."""

    candidates = [item for item in tree if _is_source_candidate(item)]
    candidates.sort(key=lambda item: (-_source_priority(item.path), item.path.casefold()))
    selected_paths: set[str] = set()
    selected: list[GitHubTreeItemDto] = []

    def add(item: GitHubTreeItemDto) -> None:
        if item.path not in selected_paths and len(selected) < MAX_SOURCE_FILES:
            selected.append(item)
            selected_paths.add(item.path)

    for item in candidates:
        if PurePosixPath(item.path.casefold()).name in _PRIORITY_NAMES:
            add(item)

    represented_buckets: set[str] = set()
    representative_root_counts: dict[str, int] = defaultdict(int)
    for item in candidates:
        bucket = _semantic_bucket(item.path)
        root = _selection_root(item.path)
        if bucket not in represented_buckets and representative_root_counts[root] < 16:
            add(item)
            represented_buckets.add(bucket)
            representative_root_counts[root] += 1

    remaining_by_root: dict[str, deque[GitHubTreeItemDto]] = defaultdict(deque)
    for item in candidates:
        if item.path not in selected_paths:
            remaining_by_root[_selection_root(item.path)].append(item)
    roots = sorted(remaining_by_root)
    while len(selected) < MAX_SOURCE_FILES and roots:
        next_roots: list[str] = []
        for root in roots:
            queue = remaining_by_root[root]
            if queue:
                add(queue.popleft())
            if queue:
                next_roots.append(root)
            if len(selected) == MAX_SOURCE_FILES:
                break
        roots = next_roots
    return [item.path for item in selected]


def analyze_source(
    documents: list[SourceDocument],
    *,
    repository_description: str | None,
) -> ProjectUnderstanding:
    """Build a deterministic, evidence-backed project map from repository source."""

    if not documents:
        return ProjectUnderstanding(
            method=UnderstandingMethod.SOURCE_GRAPH,
            purpose=repository_description or "No readable source files were available.",
            system_shape="RepoIntel could not inspect enough source to infer the system shape.",
            stack=[],
            workspaces=[],
            connections=[],
            layers=[],
            modules=[],
            critical_flows=[],
            entry_points=[],
            onboarding_tour=[],
            source_files_analyzed=0,
            relationships_found=0,
            limitations=["No readable source files were available for architecture analysis."],
        )

    documents_by_path = {document.path: document for document in documents}
    workspace_manifests = _detect_workspace_manifests(documents)
    workspace_by_id = {workspace.id: workspace for workspace in workspace_manifests}
    package_entries = _package_entries(workspace_manifests, documents_by_path)
    module_paths: dict[str, list[str]] = defaultdict(list)
    module_metadata: dict[str, tuple[str, str, str | None]] = {}
    file_modules: dict[str, str] = {}

    for document in documents:
        module_id, module_name, category, workspace_id = _module_identity(
            document.path, workspace_manifests
        )
        module_paths[module_id].append(document.path)
        module_metadata[module_id] = (module_name, category, workspace_id)
        file_modules[document.path] = module_id

    module_edges: dict[str, set[str]] = defaultdict(set)
    relationship_count = 0
    for document in documents:
        source_module = file_modules[document.path]
        for imported_path in _resolved_imports(
            document, documents_by_path, workspace_manifests, package_entries
        ):
            target_module = file_modules[imported_path]
            if source_module == target_module:
                continue
            if target_module not in module_edges[source_module]:
                relationship_count += 1
            module_edges[source_module].add(target_module)

    all_modules = [
        ArchitectureModule(
            id=module_id,
            name=module_metadata[module_id][0],
            category=module_metadata[module_id][1],
            responsibility=_responsibility(module_metadata[module_id][0]),
            paths=sorted(paths)[:6],
            depends_on=sorted(module_edges[module_id]),
            evidence_paths=sorted(paths)[:4],
            workspace_id=module_metadata[module_id][2],
        )
        for module_id, paths in module_paths.items()
    ]
    all_modules.sort(key=lambda module: (_category_order(module.category), module.name.casefold()))
    modules = _select_visible_modules(all_modules)
    visible_ids = {module.id for module in modules}
    modules = [
        module.model_copy(
            update={
                "depends_on": [
                    dependency for dependency in module.depends_on if dependency in visible_ids
                ]
            }
        )
        for module in modules
    ]

    runtime_connections = _detect_runtime_connections(
        documents,
        file_modules,
        workspace_by_id,
    )
    for connection in runtime_connections:
        if connection.target_module_id not in module_edges[connection.source_module_id]:
            relationship_count += 1
        module_edges[connection.source_module_id].add(connection.target_module_id)

    visible_ids = {module.id for module in modules}
    modules = [
        module.model_copy(
            update={
                "depends_on": [
                    dependency
                    for dependency in sorted(module_edges[module.id])
                    if dependency in visible_ids
                ]
            }
        )
        for module in modules
    ]

    workspaces = _build_workspaces(workspace_manifests)
    connections = _build_workspace_connections(workspace_manifests, runtime_connections)
    layers = _build_layers(modules)
    entry_points = _entry_points(documents)
    stack = _detect_stack(documents)
    purpose = _project_purpose(documents, repository_description)
    critical_flows = _build_flows(modules, module_edges, runtime_connections)
    onboarding_tour = _build_onboarding_tour(documents, modules, entry_points)

    visible_layer_names = ", ".join(layer.name for layer in layers)
    workspace_shape = (
        f" across {len(workspaces)} independently named apps and packages"
        if len(workspaces) > 1
        else ""
    )
    system_shape = (
        f"The repository separates into {visible_layer_names}{workspace_shape}. "
        f"RepoIntel found {len(modules)} functional areas and "
        f"{relationship_count} cross-boundary source relationships."
        if layers
        else "The repository is small and does not expose clear architectural layers yet."
    )

    limitations: list[str] = []
    if len(documents) == MAX_SOURCE_FILES:
        limitations.append(
            f"Architecture is based on the {MAX_SOURCE_FILES} highest-signal source files."
        )
    limitations.append(
        "Dependency relationships are inferred from static imports and may omit runtime wiring."
    )

    return ProjectUnderstanding(
        method=UnderstandingMethod.SOURCE_GRAPH,
        purpose=purpose,
        system_shape=system_shape,
        stack=stack,
        workspaces=workspaces,
        connections=connections,
        layers=layers,
        modules=modules,
        critical_flows=critical_flows,
        entry_points=entry_points,
        onboarding_tour=onboarding_tour,
        source_files_analyzed=len(documents),
        relationships_found=relationship_count,
        limitations=limitations,
    )


def _is_source_candidate(item: GitHubTreeItemDto) -> bool:
    if item.type != "blob" or item.size is None or item.size > MAX_SOURCE_FILE_BYTES:
        return False
    lowered = item.path.casefold()
    path = PurePosixPath(lowered)
    if lowered.startswith(".env") and path.name != ".env.example":
        return False
    if any(
        segment in _EXCLUDED_SEGMENTS or segment.startswith("__test") for segment in path.parts[:-1]
    ):
        return False
    if ".test." in path.name or ".spec." in path.name:
        return False
    if path.name.startswith(".") and path.name not in {".env.example"}:
        return False
    if path.name in _PRIORITY_NAMES:
        return True
    return path.suffix in _SOURCE_EXTENSIONS and not lowered.endswith(_EXCLUDED_SUFFIXES)


def _source_priority(path_value: str) -> int:
    path = PurePosixPath(path_value.casefold())
    score = 0
    if path.name in _PRIORITY_NAMES:
        score += 1_000
    if path.name in _ENTRY_NAMES:
        score += 600
    if len(path.parts) <= 3:
        score += 220
    signal_words = {
        "api": 180,
        "auth": 170,
        "config": 150,
        "domain": 180,
        "model": 150,
        "onboarding": 170,
        "provider": 130,
        "resume": 170,
        "route": 160,
        "schema": 150,
        "service": 160,
    }
    for word, weight in signal_words.items():
        if word in path_value.casefold():
            score += weight
    return score


def _semantic_bucket(path_value: str) -> str:
    parts = PurePosixPath(path_value).parts
    if len(parts) == 1:
        return f"$root/{parts[0].casefold()}"
    root = parts[0].casefold()
    if root in {"apps", "packages"} and len(parts) >= 2:
        workspace = f"{root}/{parts[1].casefold()}"
        feature_parts = [
            part
            for part in parts[2:-1]
            if part.casefold()
            not in {"app", "components", "lib", "routes", "screens", "src", "views"}
            and not part.startswith("(")
        ]
        feature = feature_parts[0].casefold() if feature_parts else "$root"
        return f"{workspace}/{feature}"
    if root in {"app", "components", "features", "lib", "modules", "src"}:
        feature_parts = [part for part in parts[1:-1] if not part.startswith("(")]
        feature = feature_parts[0].casefold() if feature_parts else "$root"
        return f"{root}/{feature}"
    return root


def _selection_root(path_value: str) -> str:
    parts = PurePosixPath(path_value).parts
    if len(parts) >= 2 and parts[0].casefold() in {"apps", "packages"}:
        return "/".join(part.casefold() for part in parts[:2])
    return parts[0].casefold()


def _detect_workspace_manifests(documents: list[SourceDocument]) -> list[_WorkspaceManifest]:
    manifests: list[_WorkspaceManifest] = []
    for document in documents:
        path = PurePosixPath(document.path)
        if path.name.casefold() != "package.json" or len(path.parts) < 3:
            continue
        if path.parts[0].casefold() not in {"apps", "packages"}:
            continue
        try:
            payload = json.loads(document.content)
        except (json.JSONDecodeError, TypeError):
            payload = {}
        if not isinstance(payload, dict):
            payload = {}
        dependencies = {
            **_string_mapping(payload.get("dependencies")),
            **_string_mapping(payload.get("devDependencies")),
        }
        workspace_path = "/".join(path.parts[:2])
        package_name = str(payload.get("name") or path.parts[1])
        kind = _workspace_kind(workspace_path, dependencies)
        manifests.append(
            _WorkspaceManifest(
                id=_slug(f"workspace-{workspace_path}"),
                name=_display_name(path.parts[1]),
                package_name=package_name,
                path=workspace_path,
                kind=kind,
                technologies=tuple(_workspace_technologies(dependencies)),
                internal_dependencies=tuple(
                    sorted(
                        name
                        for name, value in dependencies.items()
                        if value.startswith("workspace:")
                    )
                ),
                evidence_path=document.path,
            )
        )
    return sorted(manifests, key=lambda item: (_workspace_kind_order(item.kind), item.path))


def _string_mapping(value: object) -> dict[str, str]:
    if not isinstance(value, dict):
        return {}
    return {str(key): str(item) for key, item in value.items()}


def _workspace_kind(path: str, dependencies: dict[str, str]) -> str:
    name = PurePosixPath(path).name.casefold()
    dependency_names = {dependency.casefold() for dependency in dependencies}
    if path.startswith("packages/"):
        return "Shared package"
    if name in {"api", "backend", "server", "worker"} or any(
        dependency in dependency_names
        for dependency in ("fastapi", "hono", "socket.io", "express", "@nestjs/core")
    ):
        return "Service"
    return "Application"


def _workspace_technologies(dependencies: dict[str, str]) -> list[str]:
    signals = {
        "@tanstack/react-start": "TanStack Start",
        "expo": "Expo",
        "fastapi": "FastAPI",
        "next": "Next.js",
        "react": "React",
        "react-native": "React Native",
        "socket.io": "Socket.IO",
        "socket.io-client": "Socket.IO client",
        "vite": "Vite",
    }
    names = {name.casefold() for name in dependencies}
    return [label for package, label in signals.items() if package in names][:4]


def _workspace_kind_order(kind: str) -> int:
    return {"Application": 0, "Service": 1, "Shared package": 2}.get(kind, 3)


def _package_entries(
    workspaces: list[_WorkspaceManifest],
    documents_by_path: dict[str, SourceDocument],
) -> dict[str, str]:
    entries: dict[str, str] = {}
    for workspace in workspaces:
        if workspace.kind != "Shared package":
            continue
        candidates = (
            f"{workspace.path}/src/index.ts",
            f"{workspace.path}/src/index.tsx",
            f"{workspace.path}/index.ts",
            f"{workspace.path}/index.tsx",
        )
        entry = next(
            (candidate for candidate in candidates if candidate in documents_by_path), None
        )
        if entry:
            entries[workspace.package_name] = entry
    return entries


def _select_visible_modules(modules: list[ArchitectureModule]) -> list[ArchitectureModule]:
    limits = {"Experience": 8, "Domain": 10, "Integration": 5, "Platform": 1}
    visible: list[ArchitectureModule] = []
    priority_words = (
        "room",
        "game",
        "realtime",
        "server",
        "runtime",
        "voice",
        "resume",
        "job",
        "onboarding",
        "product workspace",
        "dashboard",
        "auth",
        "api",
        "config",
        "provider",
        "user",
        "education",
        "experience",
        "skill",
        "project",
    )

    def relevance(module: ArchitectureModule) -> tuple[int, str]:
        name = module.name.casefold()
        rank = next(
            (index for index, word in enumerate(priority_words) if word in name),
            len(priority_words),
        )
        return rank, name

    for category in ("Experience", "Domain", "Integration", "Platform"):
        category_modules = sorted(
            (module for module in modules if module.category == category),
            key=relevance,
        )
        visible.extend(category_modules[: limits[category]])
    return visible


def _module_identity(
    path_value: str,
    workspaces: list[_WorkspaceManifest],
) -> tuple[str, str, str, str | None]:
    parts = list(PurePosixPath(path_value).parts)
    lowered = [part.casefold() for part in parts]
    root = lowered[0]

    workspace = _workspace_for_path(path_value, workspaces)
    if workspace is not None:
        relative_parts = parts[len(PurePosixPath(workspace.path).parts) :]
        relative_path = "/".join(relative_parts).casefold()
        if _is_workspace_tooling(relative_path):
            name = f"{workspace.name} · Tooling"
            return (
                _slug(f"{workspace.id}-platform-tooling"),
                name,
                "Platform",
                workspace.id,
            )
        feature = _workspace_feature(relative_parts, workspace)
        name = f"{workspace.name} · {_display_name(feature)}"
        category = _workspace_module_category(workspace, relative_parts, feature)
        return _slug(f"{workspace.id}-{category}-{feature}"), name, category, workspace.id

    if root == "app":
        candidates = [part for part in parts[1:-1] if not part.startswith("(")]
        feature = candidates[0] if candidates else "Routes"
        if feature.casefold() == "app":
            feature = "Product workspace"
        name = _display_name(feature)
        return _slug(f"experience-{name}"), name, "Experience", None
    if root in {"components", "screens", "views"}:
        feature = parts[1] if len(parts) > 2 else "Shared interface"
        name = _display_name(feature)
        category = "Experience" if feature.casefold() not in {"providers"} else "Integration"
        return _slug(f"experience-{name}"), name, category, None
    if root in {"lib", "features", "modules", "domain"}:
        feature = parts[1] if len(parts) > 2 else root
        name = _display_name(feature)
        category = _category_for_name(name)
        return _slug(f"{category}-{name}"), name, category, None
    if root == "packages" and len(parts) > 2:
        name = _display_name(parts[1])
        return _slug(f"domain-{name}"), name, "Domain", None
    if root in {"api", "server", "backend", "services", "providers", "db", "database"}:
        feature = parts[1] if len(parts) > 2 else root
        name = _display_name(feature)
        return _slug(f"integration-{name}"), name, "Integration", None
    if root == "src" and len(parts) > 2:
        feature = parts[2] if len(parts) > 3 else parts[1]
        name = _display_name(feature)
        category = _category_for_name(name)
        return _slug(f"{category}-{name}"), name, category, None

    return "platform-foundation", "Project foundation", "Platform", None


def _is_workspace_tooling(relative_path: str) -> bool:
    path = PurePosixPath(relative_path)
    return path.name in {
        "app.json",
        "components.json",
        "eslint.config.js",
        "eslint.config.ts",
        "metro.config.js",
        "package.json",
        "tsconfig.json",
        "tsconfig.lint.json",
        "vite.config.ts",
    } or any(part.startswith(".") for part in path.parts[:-1])


def _workspace_for_path(
    path_value: str,
    workspaces: list[_WorkspaceManifest],
) -> _WorkspaceManifest | None:
    return next(
        (
            workspace
            for workspace in workspaces
            if path_value == workspace.path or path_value.startswith(f"{workspace.path}/")
        ),
        None,
    )


def _workspace_feature(relative_parts: list[str], workspace: _WorkspaceManifest) -> str:
    if not relative_parts or relative_parts[0].casefold() == "package.json":
        return "runtime" if workspace.kind != "Shared package" else "foundation"
    file_name = PurePosixPath(relative_parts[-1]).stem
    candidates = [
        part
        for part in relative_parts[:-1]
        if part.casefold()
        not in {
            "app",
            "components",
            "glyphs",
            "hooks",
            "lib",
            "parts",
            "routes",
            "screens",
            "src",
            "styles",
            "types",
        }
        and not part.startswith("(")
    ]
    if candidates:
        return candidates[0]
    if file_name.casefold() in {"index", "main", "_layout", "__root"}:
        return "runtime" if workspace.kind != "Shared package" else "foundation"
    if file_name.casefold().startswith("room."):
        return "room"
    return file_name


def _workspace_module_category(
    workspace: _WorkspaceManifest,
    relative_parts: list[str],
    feature: str,
) -> str:
    lowered = "/".join(relative_parts).casefold()
    if workspace.kind == "Service":
        if any(word in lowered for word in ("giphy", "client", "database", "provider")):
            return "Integration"
        return "Integration" if feature.casefold() == "runtime" else "Domain"
    if workspace.kind == "Application":
        if any(word in lowered for word in ("realtime", "session", "provider", "config")):
            return "Integration"
        return "Experience"
    if any(word in workspace.name.casefold() for word in ("ui", "component")):
        return "Experience"
    return "Domain"


def _category_for_name(name: str) -> str:
    lowered = name.casefold()
    if any(word in lowered for word in ("api", "client", "config", "database", "provider")):
        return "Integration"
    return "Domain"


def _responsibility(name: str) -> str:
    lowered = name.casefold()
    known = {
        "auth": "Owns identity, session, and access-control behavior.",
        "authentication": "Owns identity, session, and access-control behavior.",
        "dashboard": "Presents the primary product overview and navigation surface.",
        "job": "Owns job inputs, job state, and job-specific operations.",
        "notification": "Coordinates product and user notifications.",
        "onboarding": "Guides users from account creation to a usable first state.",
        "resume": "Owns resume data, editing, generation, and presentation workflows.",
        "support": "Provides help, feedback, and customer-support surfaces.",
        "api": "Connects product code to external or backend APIs.",
        "config": "Centralizes runtime configuration and infrastructure boundaries.",
        "provider": "Wires shared runtime context and third-party integrations.",
    }
    for keyword, description in known.items():
        if keyword in lowered:
            return description
    return f"Groups the source responsible for {name.casefold()}."


def _build_layers(modules: list[ArchitectureModule]) -> list[ArchitectureLayer]:
    descriptions = {
        "Experience": "Routes and interfaces where users enter and operate the product.",
        "Domain": "Business capabilities and the rules that shape product behavior.",
        "Integration": "Boundaries to APIs, data stores, providers, and external systems.",
        "Platform": "Project-wide configuration, tooling, and operational foundations.",
    }
    layers: list[ArchitectureLayer] = []
    for category in descriptions:
        members = [module for module in modules if module.category == category]
        if not members:
            continue
        layers.append(
            ArchitectureLayer(
                id=_slug(category),
                name=category,
                responsibility=descriptions[category],
                module_ids=[module.id for module in members],
                evidence_paths=list(
                    dict.fromkeys(path for module in members for path in module.evidence_paths[:1])
                )[:5],
            )
        )
    return layers


def _resolved_imports(
    document: SourceDocument,
    documents_by_path: dict[str, SourceDocument],
    workspaces: list[_WorkspaceManifest],
    package_entries: dict[str, str],
) -> set[str]:
    imports = set(_IMPORT_PATTERN.findall(document.content))
    if document.path.endswith(".py"):
        imports.update(_PYTHON_IMPORT_PATTERN.findall(document.content))

    resolved: set[str] = set()
    for imported in imports:
        candidates = _import_candidates(
            document.path,
            imported,
            workspaces,
            package_entries,
        )
        match = next(
            (candidate for candidate in candidates if candidate in documents_by_path), None
        )
        if match:
            resolved.add(match)
    return resolved


def _import_candidates(
    source_path: str,
    imported: str,
    workspaces: list[_WorkspaceManifest],
    package_entries: dict[str, str],
) -> list[str]:
    if imported.startswith("@/"):
        workspace = _workspace_for_path(source_path, workspaces)
        base = f"{workspace.path}/src/{imported[2:]}" if workspace is not None else imported[2:]
    elif imported.startswith("."):
        base = str(PurePosixPath(source_path).parent.joinpath(imported))
    elif package_name := next(
        (
            name
            for name in sorted(package_entries, key=len, reverse=True)
            if imported == name or imported.startswith(f"{name}/")
        ),
        None,
    ):
        if imported == package_name:
            return [package_entries[package_name]]
        package_root = str(PurePosixPath(package_entries[package_name]).parents[1])
        subpath = imported.removeprefix(f"{package_name}/")
        base = f"{package_root}/src/{subpath}"
    else:
        base = imported.replace(".", "/") if source_path.endswith(".py") else imported
    normalized_parts: list[str] = []
    for part in PurePosixPath(base).parts:
        if part == "..":
            if normalized_parts:
                normalized_parts.pop()
        elif part != ".":
            normalized_parts.append(part)
    normalized = "/".join(normalized_parts)
    extensions = ("", ".ts", ".tsx", ".js", ".jsx", ".py", ".go", ".rs")
    candidates = [f"{normalized}{extension}" for extension in extensions]
    candidates.extend(
        f"{normalized}/index{extension}" for extension in (".ts", ".tsx", ".js", ".jsx", ".py")
    )
    return candidates


_SOCKET_EMIT_PATTERN = re.compile(r"\b(?:socket|activeSocket)\.emit\(\s*['\"]([^'\"]+)['\"]")
_SOCKET_HANDLER_PATTERN = re.compile(r"\bsocket\.on\(\s*['\"]([^'\"]+)['\"]")


def _detect_runtime_connections(
    documents: list[SourceDocument],
    file_modules: dict[str, str],
    workspace_by_id: dict[str, _WorkspaceManifest],
) -> list[_RuntimeConnection]:
    client_signals: dict[str, list[tuple[SourceDocument, str, str]]] = defaultdict(list)
    server_signals: dict[str, list[tuple[SourceDocument, str, str]]] = defaultdict(list)

    for document in documents:
        workspace = next(
            (
                candidate
                for candidate in workspace_by_id.values()
                if document.path.startswith(f"{candidate.path}/")
            ),
            None,
        )
        if workspace is None:
            continue
        module_id = file_modules[document.path]
        pattern = _SOCKET_HANDLER_PATTERN if workspace.kind == "Service" else _SOCKET_EMIT_PATTERN
        destination = server_signals if workspace.kind == "Service" else client_signals
        for signal in sorted(set(pattern.findall(document.content))):
            destination[signal].append((document, module_id, workspace.id))

    grouped: dict[tuple[str, str, str, str, str], dict[str, set[str]]] = defaultdict(
        lambda: {"signals": set(), "paths": set()}
    )
    for signal in sorted(client_signals.keys() & server_signals.keys()):
        feature = signal.split(":", maxsplit=1)[0].casefold()
        for source_document, source_module, source_workspace in client_signals[signal]:
            for target_document, target_module, target_workspace in server_signals[signal]:
                key = (
                    source_module,
                    target_module,
                    source_workspace,
                    target_workspace,
                    feature,
                )
                grouped[key]["signals"].add(signal)
                grouped[key]["paths"].update((source_document.path, target_document.path))

    return [
        _RuntimeConnection(
            source_module_id=key[0],
            target_module_id=key[1],
            source_workspace_id=key[2],
            target_workspace_id=key[3],
            feature=key[4],
            signals=tuple(sorted(values["signals"])),
            evidence_paths=tuple(sorted(values["paths"])),
        )
        for key, values in sorted(grouped.items())
    ]


def _build_workspaces(
    manifests: list[_WorkspaceManifest],
) -> list[ArchitectureWorkspace]:
    by_package_name = {workspace.package_name: workspace.id for workspace in manifests}
    return [
        ArchitectureWorkspace(
            id=workspace.id,
            name=workspace.name,
            path=workspace.path,
            kind=workspace.kind,
            responsibility=_workspace_responsibility(workspace),
            technologies=list(workspace.technologies),
            depends_on=[
                by_package_name[dependency]
                for dependency in workspace.internal_dependencies
                if dependency in by_package_name
            ],
            evidence_paths=[workspace.evidence_path],
        )
        for workspace in manifests
    ]


def _workspace_responsibility(workspace: _WorkspaceManifest) -> str:
    name = workspace.name.casefold()
    if workspace.kind == "Service":
        return f"Runs the {name} process and owns its runtime boundaries."
    if workspace.kind == "Application":
        return f"Delivers the {name} product experience."
    if "game" in name:
        return "Shares game rules, state, and client-server contracts."
    if "ui" in name:
        return "Shares interface components across product applications."
    if "token" in name:
        return "Shares visual tokens used by multiple renderers."
    return f"Shares the {name} capability across workspaces."


def _build_workspace_connections(
    manifests: list[_WorkspaceManifest],
    runtime_connections: list[_RuntimeConnection],
) -> list[ArchitectureConnection]:
    by_package_name = {workspace.package_name: workspace for workspace in manifests}
    connections: list[ArchitectureConnection] = []
    for workspace in manifests:
        for dependency in workspace.internal_dependencies:
            target = by_package_name.get(dependency)
            if target is None:
                continue
            connections.append(
                ArchitectureConnection(
                    source_id=workspace.id,
                    target_id=target.id,
                    label="workspace dependency",
                    kind="source",
                    evidence_paths=[workspace.evidence_path, target.evidence_path],
                )
            )

    grouped_runtime: dict[tuple[str, str], dict[str, set[str]]] = defaultdict(
        lambda: {"features": set(), "paths": set()}
    )
    for connection in runtime_connections:
        key = (connection.source_workspace_id, connection.target_workspace_id)
        grouped_runtime[key]["features"].add(connection.feature)
        grouped_runtime[key]["paths"].update(connection.evidence_paths)
    for (source_id, target_id), values in sorted(grouped_runtime.items()):
        feature_names = ", ".join(sorted(values["features"]))
        connections.append(
            ArchitectureConnection(
                source_id=source_id,
                target_id=target_id,
                label=f"Socket.IO · {feature_names}",
                kind="runtime",
                evidence_paths=sorted(values["paths"])[:4],
            )
        )
    return connections


def _detect_stack(documents: list[SourceDocument]) -> list[str]:
    haystack = "\n".join(document.content[:40_000] for document in documents).casefold()
    technologies = {
        "Next.js": ('"next":', "next.config"),
        "TanStack Start": ("@tanstack/react-start",),
        "React": ('"react"', "from 'react'", 'from "react"'),
        "React Native": ('"react-native"',),
        "Expo": ('"expo"', "expo-router"),
        "TypeScript": ("typescript", "tsconfig"),
        "Tailwind CSS": ("tailwindcss", "@tailwind"),
        "FastAPI": ("fastapi",),
        "Django": ("django",),
        "PostgreSQL": ("postgresql", "psycopg"),
        "Redis": ("redis",),
        "Clerk": ("@clerk",),
        "TanStack Query": ("@tanstack/react-query",),
        "Sentry": ("@sentry", "sentry-sdk"),
        "PostHog": ("posthog",),
        "Socket.IO": ('"socket.io"', '"socket.io-client"'),
        "Turborepo": ('"turbo"', "turbo.json"),
        "Docker": ("dockerfile", "docker compose"),
    }
    return [
        name
        for name, signals in technologies.items()
        if any(signal in haystack for signal in signals)
    ]


def _project_purpose(
    documents: list[SourceDocument],
    repository_description: str | None,
) -> str:
    readme = next(
        (document.content for document in documents if document.path.casefold() == "readme.md"), ""
    )
    for block in re.split(r"\n\s*\n", readme):
        cleaned = re.sub(r"<[^>]+>|\[!?[^\]]*\]\([^)]*\)|[#*_>`]", "", block).strip()
        if len(cleaned) >= 45 and not cleaned.casefold().startswith(("badge", "table of contents")):
            return " ".join(cleaned.split())[:420]
    return repository_description or "The repository does not state its product purpose clearly."


def _entry_points(documents: list[SourceDocument]) -> list[str]:
    preferred = [
        document.path
        for document in documents
        if PurePosixPath(document.path).name.casefold() in _ENTRY_NAMES
    ]
    preferred.sort(key=lambda path: (_source_priority(path) * -1, path))
    return preferred[:10]


def _build_flows(
    modules: list[ArchitectureModule],
    edges: dict[str, set[str]],
    runtime_connections: list[_RuntimeConnection],
) -> list[CriticalFlow]:
    by_id = {module.id: module for module in modules}
    name_counts = Counter(module.name for module in modules)
    experience = [module for module in modules if module.category == "Experience"]
    domain = [module for module in modules if module.category == "Domain"]
    integration = [module for module in modules if module.category == "Integration"]
    flows: list[CriticalFlow] = []

    runtime_by_feature: dict[str, list[_RuntimeConnection]] = defaultdict(list)
    for connection in runtime_connections:
        if connection.source_module_id in by_id and connection.target_module_id in by_id:
            runtime_by_feature[connection.feature].append(connection)

    for feature, feature_connections in sorted(
        runtime_by_feature.items(),
        key=lambda item: (-sum(len(connection.signals) for connection in item[1]), item[0]),
    )[:4]:
        primary = sorted(
            feature_connections,
            key=lambda item: (-len(item.signals), item.source_workspace_id),
        )[0]
        source = by_id[primary.source_module_id]
        target = by_id[primary.target_module_id]
        path_ids = [source.id]

        shared_dependencies = [
            dependency
            for dependency in source.depends_on
            if dependency in target.depends_on
            and dependency in by_id
            and by_id[dependency].category == "Domain"
        ]
        if shared_dependencies:
            path_ids.append(sorted(shared_dependencies)[0])
        path_ids.append(target.id)
        downstream = next(
            (
                dependency
                for dependency in target.depends_on
                if dependency in by_id
                and by_id[dependency].category == "Domain"
                and dependency not in path_ids
            ),
            None,
        )
        if downstream:
            path_ids.append(downstream)

        signals = sorted(
            {signal for connection in feature_connections for signal in connection.signals}
        )
        steps = [
            CriticalFlowStep(
                order=index,
                label=_flow_label(by_id[module_id], name_counts),
                description=_runtime_step_description(
                    by_id[module_id],
                    position=index,
                    total=len(path_ids),
                    feature=feature,
                ),
                module_id=module_id,
                workspace_id=by_id[module_id].workspace_id,
                evidence_path=by_id[module_id].evidence_paths[0],
            )
            for index, module_id in enumerate(path_ids, start=1)
        ]
        flows.append(
            CriticalFlow(
                id=f"flow-runtime-{_slug(feature)}",
                name=_runtime_flow_name(feature),
                summary=(
                    f"{len(signals)} matched runtime signal{'s' if len(signals) != 1 else ''} "
                    "connect the client, shared contract, and authoritative server."
                ),
                steps=steps,
                signals=signals[:8],
                evidence_paths=list(
                    dict.fromkeys(
                        path
                        for connection in feature_connections
                        for path in connection.evidence_paths
                    )
                )[:6],
            )
        )

    if flows:
        return flows

    priority_words = ("onboarding", "resume", "job", "dashboard", "auth")

    def experience_priority(module: ArchitectureModule) -> tuple[int, str]:
        name = module.name.casefold()
        rank = next(
            (index for index, word in enumerate(priority_words) if word in name),
            len(priority_words),
        )
        return rank, name

    starting_modules = sorted(
        experience,
        key=experience_priority,
    )[:2]
    for start in starting_modules:
        path = _module_path(start.id, edges, by_id, domain, integration)
        if len(path) < 2:
            continue
        steps = [
            CriticalFlowStep(
                order=index,
                label=_flow_label(by_id[module_id], name_counts),
                description=by_id[module_id].responsibility,
                module_id=module_id,
                workspace_id=by_id[module_id].workspace_id,
                evidence_path=by_id[module_id].evidence_paths[0],
            )
            for index, module_id in enumerate(path, start=1)
        ]
        flows.append(
            CriticalFlow(
                id=f"flow-{start.id}",
                name=f"{start.name} path",
                summary=" → ".join(
                    _flow_label(by_id[module_id], name_counts) for module_id in path
                ),
                steps=steps,
                signals=[],
                evidence_paths=[step.evidence_path for step in steps],
            )
        )
    return flows


def _runtime_flow_name(feature: str) -> str:
    known = {
        "game": "Gameplay command flow",
        "room": "Room lifecycle flow",
        "voice": "Voice signalling flow",
        "chat": "Chat message flow",
        "auth": "Authentication flow",
    }
    return known.get(feature.casefold(), f"{_display_name(feature)} runtime flow")


def _runtime_step_description(
    module: ArchitectureModule,
    *,
    position: int,
    total: int,
    feature: str,
) -> str:
    if position == 1:
        return f"Initiates the {feature} interaction from a product surface."
    if position == total:
        return f"Applies the authoritative {feature} behavior and state changes."
    if module.category == "Domain":
        return f"Defines the shared {feature} rules and client-server contract."
    return f"Receives, validates, and routes the {feature} command on the server."


def _flow_label(module: ArchitectureModule, name_counts: Counter[str]) -> str:
    if name_counts[module.name] == 1:
        return module.name
    return f"{module.name} {module.category.casefold()}"


def _module_path(
    start: str,
    edges: dict[str, set[str]],
    by_id: dict[str, ArchitectureModule],
    domain: list[ArchitectureModule],
    integration: list[ArchitectureModule],
) -> list[str]:
    target_ids = {module.id for module in integration}
    queue: deque[list[str]] = deque([[start]])
    visited = {start}
    while queue:
        path = queue.popleft()
        if len(path) > 1 and path[-1] in target_ids:
            return path[:4]
        for target in sorted(edges.get(path[-1], set())):
            if target in by_id and target not in visited:
                visited.add(target)
                queue.append([*path, target])

    fallback_domain = next((module for module in domain if module.id != start), None)
    fallback_integration = integration[0] if integration else None
    fallback = [start]
    if fallback_domain:
        fallback.append(fallback_domain.id)
    if fallback_integration:
        fallback.append(fallback_integration.id)
    return fallback


def _build_onboarding_tour(
    documents: list[SourceDocument],
    modules: list[ArchitectureModule],
    entry_points: list[str],
) -> list[OnboardingStep]:
    paths = {document.path for document in documents}
    steps: list[OnboardingStep] = []
    read_first = [path for path in ("README.md", "package.json", "pyproject.toml") if path in paths]
    if read_first:
        steps.append(
            OnboardingStep(
                order=1,
                title="Orient yourself",
                reason="Learn the product promise, runtime, and primary dependencies.",
                paths=read_first,
            )
        )
    if entry_points:
        steps.append(
            OnboardingStep(
                order=len(steps) + 1,
                title="Follow an entry point",
                reason="See how control enters the application before reading individual features.",
                paths=entry_points[:3],
            )
        )
    domain_paths = [module.paths[0] for module in modules if module.category == "Domain"][:3]
    if domain_paths:
        steps.append(
            OnboardingStep(
                order=len(steps) + 1,
                title="Learn the product domains",
                reason=(
                    "These files contain the capabilities users experience, "
                    "not just framework glue."
                ),
                paths=domain_paths,
            )
        )
    integration_paths = [module.paths[0] for module in modules if module.category == "Integration"][
        :3
    ]
    if integration_paths:
        steps.append(
            OnboardingStep(
                order=len(steps) + 1,
                title="Find the system boundaries",
                reason=(
                    "Understand where data, APIs, providers, and external services "
                    "cross the codebase."
                ),
                paths=integration_paths,
            )
        )
    return steps


def _display_name(value: str) -> str:
    spaced = re.sub(r"[-_]", " ", value)
    spaced = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", spaced)
    return spaced.strip().capitalize()


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")


def _category_order(category: str) -> int:
    return {"Experience": 0, "Domain": 1, "Integration": 2, "Platform": 3}.get(category, 4)


def compact_understanding_context(understanding: ProjectUnderstanding) -> str:
    """Return the deterministic graph as compact JSON for optional AI refinement."""

    payload = {
        "purpose": understanding.purpose,
        "stack": understanding.stack,
        "workspaces": [
            {
                "id": workspace.id,
                "name": workspace.name,
                "kind": workspace.kind,
                "path": workspace.path,
                "depends_on": workspace.depends_on,
                "evidence_paths": workspace.evidence_paths,
            }
            for workspace in understanding.workspaces
        ],
        "connections": [
            {
                "source_id": connection.source_id,
                "target_id": connection.target_id,
                "label": connection.label,
                "kind": connection.kind,
                "evidence_paths": connection.evidence_paths[:2],
            }
            for connection in understanding.connections
        ],
        "layers": [
            {
                "id": layer.id,
                "name": layer.name,
                "module_ids": layer.module_ids,
                "evidence_paths": layer.evidence_paths[:2],
            }
            for layer in understanding.layers
        ],
        "modules": [
            {
                "id": module.id,
                "name": module.name,
                "category": module.category,
                "responsibility": module.responsibility,
                "workspace_id": module.workspace_id,
                "depends_on": module.depends_on[:3],
                "evidence_paths": module.evidence_paths[:2],
            }
            for module in understanding.modules
        ],
        "critical_flows": [
            {
                "id": flow.id,
                "name": flow.name,
                "summary": flow.summary,
                "signals": flow.signals,
                "evidence_paths": flow.evidence_paths,
            }
            for flow in understanding.critical_flows
        ],
        "entry_points": understanding.entry_points,
    }
    return json.dumps(payload, separators=(",", ":"))
