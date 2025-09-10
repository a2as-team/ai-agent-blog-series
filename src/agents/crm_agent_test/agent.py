"""Lightweight CRM ADK agent wrapper.

This module exports `crm_agent` which is a minimal ADK Agent exposing the
crm helper functions as tools. The module keeps imports lightweight so it can
be imported in environments without optional test harness dependencies.
"""

from __future__ import annotations

from typing import Any

# Import crm helpers
import importlib
import importlib.util
import os
import sys

# Robust import for crm_tool: ADK's agent loader may set sys.path such that
# `agents` is not a top-level package. Try a package import first, then a
# relative sibling import, and finally fall back to loading the module by
# file path.
try:
    crm_tool = importlib.import_module("agents.tools.crm_tool")
except Exception:
    try:
        # If the agents package is the current working package (ADK may have
        # added the agent parent dir on sys.path), try relative import.
        crm_tool = importlib.import_module("tools.crm_tool")
    except Exception:
        # Fallback: load from the file path relative to this file.
        here = os.path.dirname(os.path.abspath(__file__))
        candidate = os.path.join(here, "..", "tools", "crm_tool.py")
        candidate = os.path.normpath(candidate)
        if os.path.exists(candidate):
            spec = importlib.util.spec_from_file_location("crm_tool", candidate)
            crm_tool = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(crm_tool)  # type: ignore
        else:
            # Re-raise a clear import error
            raise ModuleNotFoundError("Could not import crm_tool from agents.tools, tools.crm_tool, or file path")

try:
    # The repository uses google.adk in other sample agents; import only if
    # available so this module can be imported in minimal environments.
    from google.adk.agents import Agent
    from google.adk.tools import AgentTool
except Exception:  # pragma: no cover - optional dependency
    Agent = object  # type: ignore
    AgentTool = object  # type: ignore


def _wrap_tool(func: Any) -> Any:
    """Return the raw callable for use as an ADK tool.

    If ADK types are available the Agent machinery will treat plain callables
    as tools. When needed, wrap iterator/async functions in simpler callables
    that return basic types.
    """
    return func


def _stream_companies_as_list(csv_path: str = "../../data/companies.csv") -> list[dict[str, str]]:
    """Wrapper around yield_companies that returns a list for ADK compatibility.

    ADK's automatic function parsing doesn't handle Iterator return types well.
    This wrapper collects the companies into a list which works better with
    the ADK tool machinery.

    Args:
        csv_path: Path to CSV file with company data.

    Returns:
        List of company dictionaries matching yield_companies output shape.
    """
    return list(crm_tool.yield_companies(csv_path))


# Export a crm_agent variable. If ADK isn't available, crm_agent will be a
# placeholder object to keep imports safe for test environments.
try:
    crm_agent = Agent(
        name="crm_agent",
        model="gemini-2.5-flash",
        description="CRM specialist agent exposing CSV and Sheets helpers",
        instruction=(
            "Provide CRM data operations. Use provided tools for CSV reading, "
            "dictionary lookups, streaming processing, and optional Google Sheets integration."
        ),
        tools=[
            _wrap_tool(crm_tool.get_companies_from_csv),
            _wrap_tool(crm_tool.get_companies_dict),
            _wrap_tool(_stream_companies_as_list),
            # yield_companies is wrapped in _stream_companies_as_list for ADK.
            # GoogleSheetsIntegration is a class; if ADK expects callables you
            # can wrap factory functions around it in the future.
        ],
    )
except Exception:
    # ADK not available: provide a simple namespace object with the same
    # attribute name so importing code can access crm_agent.tools if needed.
    class _Placeholder:
        pass

    crm_agent = _Placeholder()
    crm_agent.tools = {
        "get_companies_from_csv": crm_tool.get_companies_from_csv,
        "get_companies_dict": crm_tool.get_companies_dict,
        "stream_companies": _stream_companies_as_list,
    }


__all__ = ["crm_agent"]
