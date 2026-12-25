"""Plugin registry for extending the framework without editing core engine code."""

from aiml_planner.plugins.registry import PluginRegistry, build_default_registry

__all__ = ["PluginRegistry", "build_default_registry"]
