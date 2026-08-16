from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class RouteParam(BaseModel):
    name: str
    type_hint: str = "Any"
    default: Optional[str] = None


class DiscoveredEndpoint(BaseModel):
    name: str
    method: str
    path: str
    summary: Optional[str] = None
    parameters: List[RouteParam] = Field(default_factory=list)
    response_model: Optional[str] = None


class ExtractedApiMetadata(BaseModel):
    source_name: str
    endpoints: List[DiscoveredEndpoint] = Field(default_factory=list)
    schemas: Dict[str, Dict[str, str]] = Field(default_factory=dict)


class GenerationResult(BaseModel):
    openapi_spec: Dict[str, Any]
    markdown_docs: str
    latency_ms: float
    total_tokens: int
    is_valid_schema: bool


class CodeSubmission(BaseModel):
    source_code: str = Field(..., min_length=10)
    source_name: str = "inline_submission.py"


class HealthCheckResponse(BaseModel):
    status: str
    groq_configured: bool
    mlflow_reachable: bool
    environment: str = "production"