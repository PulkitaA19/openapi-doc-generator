import os
import pytest

# Ensure tests run with clean mock values without hitting live network/db
os.environ["GROQ_API_KEY"] = "gsk_test_mock_key"
os.environ["MLFLOW_TRACKING_URI"] = "sqlite:///:memory:"
os.environ["LOG_LEVEL"] = "WARNING"