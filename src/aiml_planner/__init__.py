"""AI/ML Study Planner Framework."""

from aiml_planner.config import load_config
from aiml_planner.core.engine import PlannerEngine
from aiml_planner.core.interfaces import (
    ReportExporter,
    RoadmapProvider,
    SchedulerStrategy,
    StorageBackend,
)
from aiml_planner.models import (
    MonthPlan,
    PlanConfig,
    ProgressEntry,
    ProgressSummary,
    ScheduleSlot,
    StudyPlan,
    Task,
    TaskCategory,
    TaskStatus,
    WeekPlan,
)
from aiml_planner.plugins.registry import PluginRegistry, build_default_registry

__version__ = "0.1.0"

__all__ = [
    "MonthPlan",
    "PlanConfig",
    "PlannerEngine",
    "PluginRegistry",
    "ProgressEntry",
    "ProgressSummary",
    "ReportExporter",
    "RoadmapProvider",
    "ScheduleSlot",
    "SchedulerStrategy",
    "StorageBackend",
    "StudyPlan",
    "Task",
    "TaskCategory",
    "TaskStatus",
    "WeekPlan",
    "__version__",
    "build_default_registry",
    "load_config",
]
