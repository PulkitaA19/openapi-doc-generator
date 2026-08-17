import json
import logging
import time
from typing import Tuple
from groq import Groq
from openapi_gen.config import get_settings
from openapi_gen.core.models import ExtractedApiMetadata, GenerationResult
from openapi_gen.services.telemetry import TelemetryTracker

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a senior API architect.
Analyze the provided AST metadata of a FastAPI backend and generate:
1. A valid OpenAPI 3.0.0 JSON specification under the key "openapi_spec".
2. Clean, readable developer markdown docs under the key "markdown_docs".

Respond strictly with a JSON object:
{
  "openapi_spec": { ... },
  "markdown_docs": "..."
}
Do not enclose the response in markdown code blocks. Ensure OpenAPI schemas reference models correctly."""


class DocumentationService:

    def __init__(self, telemetry: TelemetryTracker):
        self.settings = get_settings()
        self.client = Groq(api_key=self.settings.groq_api_key)
        self.telemetry = telemetry

    def generate(
            self, metadata: ExtractedApiMetadata
    ) -> GenerationResult:
        start_time = time.perf_counter()
        user_prompt = (
            f"File: {metadata.source_name}\n"
            f"AST Analysis Result:\n{metadata.model_dump_json(indent=2)}"
        )

        response = self.client.chat.completions.create(
            model=self.settings.groq_model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.1,
        )

        latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
        raw_text = response.choices[0].message.content
        usage = response.usage

        is_valid = True
        try:
            payload = json.loads(raw_text)
            spec = payload.get("openapi_spec", {})
            docs = payload.get("markdown_docs", "")
            if not spec or not docs:
                is_valid = False
        except json.JSONDecodeError as e:
            logger.error(f"Malformed JSON from Groq: {e}")
            is_valid = False
            spec = {}
            docs = f"# Generation Failed\n\nLLM output was not valid JSON: {e}"

        # Record telemetry
        self.telemetry.log_run(
            run_name=f"ast_doc_{metadata.source_name}",
            metrics={
                "latency_ms": latency_ms,
                "prompt_tokens": usage.prompt_tokens,
                "completion_tokens": usage.completion_tokens,
                "total_tokens": usage.total_tokens,
                "is_valid_schema": 1.0 if is_valid else 0.0,
            },
            params={
                "source_file": metadata.source_name,
                "endpoints_found": len(metadata.endpoints),
                "model_name": self.settings.groq_model,
            },
            artifacts={
                "openapi.json": json.dumps(spec, indent=2),
                "API_DOCS.md": docs,
            },
        )

        return GenerationResult(
            openapi_spec=spec,
            markdown_docs=docs,
            latency_ms=latency_ms,
            total_tokens=usage.total_tokens,
            is_valid_schema=is_valid,
        )