import logging
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from openapi_gen.api.dependencies import get_doc_service, get_telemetry_tracker
from openapi_gen.config import get_settings
from openapi_gen.core.ast_extractor import extract_metadata_from_code
from openapi_gen.core.models import (
    CodeSubmission,
    GenerationResult,
    HealthCheckResponse,
)
from openapi_gen.services.groq_service import DocumentationService
from openapi_gen.services.telemetry import TelemetryTracker

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get(
    "/health",
    response_model=HealthCheckResponse,
    status_code=status.HTTP_200_OK,
)
def health(
        telemetry: TelemetryTracker = Depends(get_telemetry_tracker),
):
    settings = get_settings()
    return HealthCheckResponse(
        status="healthy",
        groq_configured=bool(
            settings.groq_api_key
            and not settings.groq_api_key.startswith("gsk_your_actual")
        ),
        mlflow_reachable=telemetry.ping(),
    )


@router.post(
    "/api/v1/generate/code",
    response_model=GenerationResult,
    status_code=status.HTTP_200_OK,
)
def generate_from_raw_code(
        payload: CodeSubmission,
        service: DocumentationService = Depends(get_doc_service),
):
    try:
        metadata = extract_metadata_from_code(
            source_code=payload.source_code,
            source_name=payload.source_name,
        )
        if not metadata.endpoints:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="No FastAPI route endpoints detected in provided source code.",
            )
        return service.generate(metadata)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)
        )


@router.post(
    "/api/v1/generate/file",
    response_model=GenerationResult,
    status_code=status.HTTP_200_OK,
)
async def generate_from_uploaded_file(
        file: UploadFile = File(...),
        service: DocumentationService = Depends(get_doc_service),
):
    if not file.filename.endswith(".py"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be a Python (.py) file.",
        )

    try:
        content = await file.read()
        source_code = content.decode("utf-8")
        metadata = extract_metadata_from_code(
            source_code=source_code,
            source_name=file.filename,
        )
        if not metadata.endpoints:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"No route endpoints found in {file.filename}.",
            )
        return service.generate(metadata)
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File encoding must be UTF-8.",
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)
        )