"""Lightweight CRM ADK agent wrapper.

This module exports `crm_agent` which is a minimal ADK Agent exposing the
crm helper functions as tools. The module keeps imports lightweight so it can
be imported in environments without optional test harness dependencies.
"""

from __future__ import annotations

from typing import Any

# Import crm helpers
from agents.tools import crm_tool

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
    as tools. This helper exists in case you want to adapt function shapes in
    the future.
    """
    return func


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
            _wrap_tool(crm_tool.yield_companies),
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
        "yield_companies": crm_tool.yield_companies,
    }


__all__ = ["crm_agent"]
