import tree_sitter_javascript
import tree_sitter_typescript
from tree_sitter import Language, Node, Parser

from repointel_api.domain.evidence import (
    IndexedSourceRelationship,
    IndexedSourceSymbol,
    SourceLanguage,
    SourceRelationshipKind,
    SourceSymbolKind,
)
from repointel_api.intelligence.indexing.files import SourceDocument

_JAVASCRIPT = Language(tree_sitter_javascript.language())
_TYPESCRIPT = Language(tree_sitter_typescript.language_typescript())
_TSX = Language(tree_sitter_typescript.language_tsx())
_JAVASCRIPT_PARSER = Parser(_JAVASCRIPT)
_TYPESCRIPT_PARSER = Parser(_TYPESCRIPT)
_TSX_PARSER = Parser(_TSX)


def index_typescript_document(
    document: SourceDocument,
) -> tuple[list[IndexedSourceSymbol], list[IndexedSourceRelationship], list[str]]:
    parser = _parser_for(document.metadata.language)
    source = document.text.encode()
    tree = parser.parse(source)
    symbols: list[IndexedSourceSymbol] = []
    relationships: list[IndexedSourceRelationship] = []

    for top_level_node in tree.root_node.named_children:
        node = _unwrap_export(top_level_node)
        if node.type == "import_statement":
            target = _string_child(node, source)
            if target:
                relationships.append(
                    IndexedSourceRelationship(
                        source_path=document.metadata.path,
                        target_path=None,
                        kind=SourceRelationshipKind.IMPORTS,
                        target_text=target,
                        evidence_line=node.start_point.row + 1,
                    )
                )
        symbol = _symbol_from_node(document.metadata.path, node, source)
        if symbol is not None:
            symbols.append(symbol)
        if node.type == "class_declaration":
            body = node.child_by_field_name("body")
            if body is not None:
                symbols.extend(
                    symbol
                    for child in body.named_children
                    if (symbol := _symbol_from_node(document.metadata.path, child, source))
                    is not None
                )
        if node.type in {"lexical_declaration", "variable_declaration"}:
            symbols.extend(_variable_symbols(document.metadata.path, node, source))

    limitations = []
    if tree.root_node.has_error:
        limitations.append(f"Parsed {document.metadata.path} with syntax recovery.")
    return symbols, relationships, limitations


def _parser_for(language: SourceLanguage) -> Parser:
    if language is SourceLanguage.TSX:
        return _TSX_PARSER
    if language in {SourceLanguage.JAVASCRIPT, SourceLanguage.JSX}:
        return _JAVASCRIPT_PARSER
    return _TYPESCRIPT_PARSER


def _string_child(node: Node, source: bytes) -> str | None:
    for child in node.children:
        if child.type == "string":
            return source[child.start_byte + 1 : child.end_byte - 1].decode(errors="replace")
    return None


def _unwrap_export(node: Node) -> Node:
    if node.type != "export_statement":
        return node
    declaration = node.child_by_field_name("declaration")
    if declaration is not None:
        return declaration
    return next(
        (
            child
            for child in node.named_children
            if child.type
            in {
                "class_declaration",
                "function_declaration",
                "interface_declaration",
                "lexical_declaration",
                "type_alias_declaration",
                "variable_declaration",
            }
        ),
        node,
    )


def _variable_symbols(path: str, declaration: Node, source: bytes) -> list[IndexedSourceSymbol]:
    symbols: list[IndexedSourceSymbol] = []
    for child in declaration.named_children:
        if child.type != "variable_declarator":
            continue
        name_node = child.child_by_field_name("name")
        value_node = child.child_by_field_name("value")
        if name_node is None:
            continue
        name = source[name_node.start_byte : name_node.end_byte].decode(errors="replace")
        kind = (
            SourceSymbolKind.FUNCTION
            if value_node is not None
            and value_node.type in {"arrow_function", "function_expression"}
            else SourceSymbolKind.VARIABLE
        )
        start_line = child.start_point.row + 1
        signature_end = min(child.end_byte, child.start_byte + 500)
        symbols.append(
            IndexedSourceSymbol(
                key=f"{path}:{name}:{start_line}",
                path=path,
                name=name,
                qualified_name=name,
                kind=kind,
                start_line=start_line,
                end_line=child.end_point.row + 1,
                signature=source[child.start_byte : signature_end]
                .decode(errors="replace")
                .strip()[:500],
            )
        )
    return symbols


def _symbol_from_node(path: str, node: Node, source: bytes) -> IndexedSourceSymbol | None:
    kinds = {
        "class_declaration": SourceSymbolKind.CLASS,
        "function_declaration": SourceSymbolKind.FUNCTION,
        "interface_declaration": SourceSymbolKind.INTERFACE,
        "type_alias_declaration": SourceSymbolKind.TYPE,
        "method_definition": SourceSymbolKind.METHOD,
    }
    kind = kinds.get(node.type)
    if kind is None:
        return None
    name_node = node.child_by_field_name("name")
    if name_node is None:
        return None
    name = source[name_node.start_byte : name_node.end_byte].decode(errors="replace")
    start_line = node.start_point.row + 1
    signature_end = min(node.end_byte, source.find(b"{", node.start_byte, node.end_byte))
    if signature_end < node.start_byte:
        signature_end = min(node.end_byte, node.start_byte + 240)
    return IndexedSourceSymbol(
        key=f"{path}:{name}:{start_line}",
        path=path,
        name=name,
        qualified_name=name,
        kind=kind,
        start_line=start_line,
        end_line=node.end_point.row + 1,
        signature=source[node.start_byte : signature_end].decode(errors="replace").strip()[:500],
    )
