import ast
import logging
from typing import Dict, List, Optional
from openapi_gen.core.models import (
    DiscoveredEndpoint,
    ExtractedApiMetadata,
    RouteParam,
)

logger = logging.getLogger(__name__)

SUPPORTED_HTTP_METHODS = {"get", "post", "put", "delete", "patch"}


class EndpointVisitor(ast.NodeVisitor):

    def __init__(self, source_name: str):
        self.source_name = source_name
        self.endpoints: List[DiscoveredEndpoint] = []
        self.schemas: Dict[str, Dict[str, str]] = {}

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        # Detect Pydantic models by checking attributes
        field_map: Dict[str, str] = {}
        for item in node.body:
            if isinstance(item, ast.AnnAssign) and isinstance(
                    item.target, ast.Name
            ):
                field_type = (
                    ast.unparse(item.annotation)
                    if item.annotation
                    else "typing.Any"
                )
                field_map[item.target.id] = field_type

        if field_map:
            self.schemas[node.name] = field_map

        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._inspect_function(node)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._inspect_function(node)
        self.generic_visit(node)

    def _inspect_function(self, node: ast.AST) -> None:
        for decorator in getattr(node, "decorator_list", []):
            if not isinstance(decorator, ast.Call) or not isinstance(
                    decorator.func, ast.Attribute
            ):
                continue

            method_candidate = decorator.func.attr.lower()
            if method_candidate not in SUPPORTED_HTTP_METHODS:
                continue

            # Extract route path
            route_path = "/"
            if decorator.args and isinstance(decorator.args[0], ast.Constant):
                route_path = str(decorator.args[0].value)

            # Extract response_model kwarg if present
            response_model = None
            for kw in decorator.keywords:
                if kw.arg == "response_model":
                    response_model = ast.unparse(kw.value)

            # Extract parameters
            params: List[RouteParam] = []
            for arg in node.args.args:
                if arg.arg in ("self", "cls"):
                    continue
                type_hint = (
                    ast.unparse(arg.annotation)
                    if arg.annotation
                    else "typing.Any"
                )
                params.append(RouteParam(name=arg.arg, type_hint=type_hint))

            docstring = ast.get_docstring(node)

            endpoint = DiscoveredEndpoint(
                name=node.name,
                method=method_candidate.upper(),
                path=route_path,
                summary=docstring.strip() if docstring else None,
                parameters=params,
                response_model=response_model,
            )
            self.endpoints.append(endpoint)
            logger.debug(
                f"Discovered endpoint: {endpoint.method} {endpoint.path}"
            )


def extract_metadata_from_code(
        source_code: str, source_name: str = "unnamed.py"
) -> ExtractedApiMetadata:
    try:
        tree = ast.parse(source_code, filename=source_name)
    except SyntaxError as e:
        logger.error(f"Syntax error while parsing code from {source_name}: {e}")
        raise ValueError(f"Invalid Python syntax in {source_name}: {e}")

    visitor = EndpointVisitor(source_name=source_name)
    visitor.visit(tree)

    return ExtractedApiMetadata(
        source_name=source_name,
        endpoints=visitor.endpoints,
        schemas=visitor.schemas,
    )