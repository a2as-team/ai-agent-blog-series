"""
CRM Agent module.

This module provides an ADK agent that exposes CRM operations like:
- Reading company data from CSV files
- Looking up companies by ID
- Streaming company records
"""

from . import agent

# Export the CRM agent as root_agent for ADK integration
root_agent = agent.crm_agent

__all__ = ["root_agent"]
