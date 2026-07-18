import ast

from repointel_api.domain.evidence import (
    IndexedSourceRelationship,
    IndexedSourceSymbol,
    SourceRelationshipKind,
    SourceSymbolKind,
)
from repointel_api.intelligence.indexing.files import SourceDocument


def index_python_document(
    document: SourceDocument,
) -> tuple[list[IndexedSourceSymbol], list[IndexedSourceRelationship], list[str]]:
    try:
        tree = ast.parse(document.text, filename=document.metadata.path)
    except SyntaxError as error:
        return [], [], [f"Could not parse {document.metadata.path}: line {error.lineno or 1}"]

    symbols: list[IndexedSourceSymbol] = []
    relationships: list[IndexedSourceRelationship] = []
    parent_names: list[str] = []

    class Visitor(ast.NodeVisitor):
        def _symbol(self, node: ast.stmt, name: str, kind: SourceSymbolKind) -> None:
            qualified = ".".join([*parent_names, name])
            symbols.append(
                IndexedSourceSymbol(
                    key=f"{document.metadata.path}:{qualified}:{node.lineno}",
                    path=document.metadata.path,
                    name=name,
                    qualified_name=qualified,
                    kind=kind,
                    start_line=node.lineno,
                    end_line=getattr(node, "end_lineno", node.lineno) or node.lineno,
                    signature=_source_line(document.text, node.lineno),
                )
            )

        def visit_ClassDef(self, node: ast.ClassDef) -> None:
            self._symbol(node, node.name, SourceSymbolKind.CLASS)
            parent_names.append(node.name)
            self.generic_visit(node)
            parent_names.pop()

        def _visit_function(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
            kind = SourceSymbolKind.METHOD if parent_names else SourceSymbolKind.FUNCTION
            self._symbol(node, node.name, kind)
            parent_names.append(node.name)
            self.generic_visit(node)
            parent_names.pop()

        def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
            self._visit_function(node)

        def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
            self._visit_function(node)

        def visit_Import(self, node: ast.Import) -> None:
            for alias in node.names:
                relationships.append(_import(document.metadata.path, alias.name, node.lineno))

        def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
            module = "." * node.level + (node.module or "")
            relationships.append(_import(document.metadata.path, module, node.lineno))

    Visitor().visit(tree)
    return symbols, relationships, []


def _source_line(text: str, line: int) -> str | None:
    lines = text.splitlines()
    return lines[line - 1].strip() if 0 < line <= len(lines) else None


def _import(path: str, target: str, line: int) -> IndexedSourceRelationship:
    return IndexedSourceRelationship(
        source_path=path,
        target_path=None,
        kind=SourceRelationshipKind.IMPORTS,
        target_text=target,
        evidence_line=line,
    )
