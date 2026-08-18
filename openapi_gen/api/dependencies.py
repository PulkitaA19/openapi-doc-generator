from functools import lru_cache
from openapi_gen.services.groq_service import DocumentationService
from openapi_gen.services.telemetry import TelemetryTracker


@lru_cache
def get_telemetry_tracker() -> TelemetryTracker:
    return TelemetryTracker()


@lru_cache
def get_doc_service() -> DocumentationService:
    telemetry = get_telemetry_tracker()
    return DocumentationService(telemetry=telemetry)