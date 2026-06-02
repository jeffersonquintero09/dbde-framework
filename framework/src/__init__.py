"""
DBDE Framework — Public API
Expose the main framework components for easy import.
"""
from framework.src.config import FrameworkConfig
from framework.src.pipeline import PipelineOrchestrator, upsert_to_delta, scd2_merge
from framework.src.quality import DataQualityRunner, QualityCheck, QualityAction, QualityReport
from framework.src.logging import get_logger, pipeline_run
from framework.src.contracts import DatasetContract, ColumnContract

__version__ = "1.0.0"
__all__ = [
    "FrameworkConfig",
    "PipelineOrchestrator",
    "upsert_to_delta",
    "scd2_merge",
    "DataQualityRunner",
    "QualityCheck",
    "QualityAction",
    "QualityReport",
    "get_logger",
    "pipeline_run",
    "DatasetContract",
    "ColumnContract",
]
