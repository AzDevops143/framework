"""Lightweight factory/registry pattern for registering pluggable components."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from aiml_planner.core.engine import PlannerEngine
from aiml_planner.exporters.csv_exporter import CsvReportExporter
from aiml_planner.exporters.markdown_exporter import MarkdownReportExporter
from aiml_planner.models import PlanConfig
from aiml_planner.providers.json_provider import JsonRoadmapProvider
from aiml_planner.schedulers.weekly_scheduler import WeeklyBudgetScheduler
from aiml_planner.storage.json_storage import JsonStorageBackend

Factory = Callable[..., Any]


class PluginRegistry:
    """Stores named factories for providers, storages, schedulers, and exporters."""

    def __init__(self) -> None:
        self._providers: dict[str, Factory] = {}
        self._storages: dict[str, Factory] = {}
        self._schedulers: dict[str, Factory] = {}
        self._exporters: dict[str, Factory] = {}

    def register_provider(self, name: str, factory: Factory) -> None:
        self._providers[name] = factory

    def register_storage(self, name: str, factory: Factory) -> None:
        self._storages[name] = factory

    def register_scheduler(self, name: str, factory: Factory) -> None:
        self._schedulers[name] = factory

    def register_exporter(self, name: str, factory: Factory) -> None:
        self._exporters[name] = factory

    def create_engine(self, config: PlanConfig) -> PlannerEngine:
        """Assemble a PlannerEngine from registered plugins matching config."""
        provider_factory = _lookup(self._providers, config.provider, "provider")
        storage_factory = _lookup(self._storages, config.storage, "storage")
        scheduler_factory = _lookup(self._schedulers, config.scheduler, "scheduler")
        exporter_factory = _lookup(self._exporters, config.exporter, "exporter")

        return PlannerEngine(
            provider=provider_factory(config),
            storage=storage_factory(config),
            scheduler=scheduler_factory(config),
            exporter=exporter_factory(config),
        )


def _lookup(table: dict[str, Factory], name: str, kind: str) -> Factory:
    if name not in table:
        available = ", ".join(sorted(table)) or "(none)"
        raise KeyError(f"Unknown {kind} plugin '{name}'. Available: {available}")
    return table[name]


def build_default_registry() -> PluginRegistry:
    """Return a PluginRegistry pre-populated with built-in plugins."""
    registry = PluginRegistry()
    registry.register_provider("json", lambda cfg: JsonRoadmapProvider(cfg.roadmap_path))
    registry.register_storage("json", lambda cfg: JsonStorageBackend(cfg.progress_path))
    registry.register_scheduler("weekly", lambda _cfg: WeeklyBudgetScheduler())
    registry.register_exporter("markdown", lambda _cfg: MarkdownReportExporter())
    registry.register_exporter("csv", lambda _cfg: CsvReportExporter())
    return registry
