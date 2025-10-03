"""
Briefing Agent module.

This module provides an ADK agent that can draft emails and follow-up messages.
"""

from .briefing_agent import sales_briefing_agent

# Export the sales briefing agent as root_agent for ADK integration
root_agent = sales_briefing_agent

