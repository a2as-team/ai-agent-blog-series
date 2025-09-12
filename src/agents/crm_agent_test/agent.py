"""Lightweight CRM ADK agent wrapper.

This module exports `crm_agent` which is a minimal ADK Agent exposing the
crm helper functions as tools. The module keeps imports lightweight so it can
be imported in environments without optional test harness dependencies.
"""

from __future__ import annotations
from typing import Any
from google.adk.agents import Agent
from google.adk.tools import AgentTool
import os

# Import crm helpers
import importlib
import importlib.util
import sys

# Robust import for crm_tool: ADK's agent loader may set sys.path such that
# `agents` is not a top-level package. Try a package import first, then a
# relative sibling import, and finally fall back to loading the module by
# file path.

crm_tool = importlib.import_module("tools.crm_tool")

# Get the absolute path to the project root
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
DEFAULT_CSV_PATH = os.path.join(PROJECT_ROOT, "data", "companies.csv")

def _wrap_tool(func: Any) -> Any:
    """Return the raw callable for use as an ADK tool.

    If ADK types are available the Agent machinery will treat plain callables
    as tools. When needed, wrap iterator/async functions in simpler callables
    that return basic types.
    """
    return func

def _stream_companies_as_list(csv_path: str = DEFAULT_CSV_PATH) -> list[dict[str, str]]:
    """Wrapper around yield_companies that returns a list for ADK compatibility.

    ADK's automatic function parsing doesn't handle Iterator return types well.
    This wrapper collects the companies into a list which works better with
    the ADK tool machinery.

    Args:
        csv_path: Path to CSV file with company data. Defaults to project's data/companies.csv.

    Returns:
        List of company dictionaries matching yield_companies output shape.
    """
    return list(crm_tool.yield_companies(csv_path))

# Create wrapper functions with absolute path defaults
def get_companies_from_csv_wrapper(csv_path: str = DEFAULT_CSV_PATH) -> list[dict[str, str]]:
    """Wrapper around get_companies_from_csv with absolute path default."""
    return crm_tool.get_companies_from_csv(csv_path)

def get_companies_dict_wrapper(csv_path: str = DEFAULT_CSV_PATH) -> dict[str, dict[str, str]]:
    """Wrapper around get_companies_dict with absolute path default."""
    return crm_tool.get_companies_dict(csv_path)

crm_agent = Agent(
        name="crm_agent",
        model="gemini-2.5-flash",
        description="CRM specialist agent exposing CSV and Sheets helpers",
        instruction=(
            "Provide CRM data operations. Use provided tools for CSV reading, "
            "dictionary lookups, streaming processing, and optional Google Sheets integration."
        ),
        tools=[
            _wrap_tool(get_companies_from_csv_wrapper),
            _wrap_tool(get_companies_dict_wrapper),
            _wrap_tool(_stream_companies_as_list),
            # yield_companies is wrapped in _stream_companies_as_list for ADK.
            # GoogleSheetsIntegration is a class; if ADK expects callables you
            # can wrap factory functions around it in the future.
        ],
)

__all__ = ["crm_agent"]