import logging
from typing import Any, Dict
import mlflow
from openapi_gen.config import get_settings

logger = logging.getLogger(__name__)


class TelemetryTracker:

    def __init__(self):
        self.settings = get_settings()
        self._init_client()

    def _init_client(self) -> None:
        try:
            mlflow.set_tracking_uri(self.settings.mlflow_tracking_uri)
            mlflow.set_experiment(self.settings.mlflow_experiment_name)
            logger.info(
                f"MLflow initialized at {self.settings.mlflow_tracking_uri}"
            )
        except Exception as e:
            logger.warning(
                f"Could not connect to MLflow: {e}. Metrics will be local-only."
            )

    def log_run(
            self,
            run_name: str,
            metrics: Dict[str, float],
            params: Dict[str, Any],
            artifacts: Dict[str, str] = None,
    ) -> None:
        try:
            with mlflow.start_run(run_name=run_name):
                mlflow.log_params(params)
                mlflow.log_metrics(metrics)
                if artifacts:
                    for filename, content in artifacts.items():
                        mlflow.log_text(content, filename)
        except Exception as e:
            logger.error(f"Failed to record run to MLflow: {e}")

    def ping(self) -> bool:
        try:
            mlflow.get_experiment_by_name(self.settings.mlflow_experiment_name)
            return True
        except Exception:
            return False