from typing import List, Dict
from google.adk.agents import Agent
from google.adk.tools import google_search, AgentTool
from agents.tools.crm_tool import get_companies_from_csv


def _format_companies_as_string(companies: List[Dict[str, str]]) -> str:
    """
    Formats a list of company dictionaries into a string.
    """
    if not companies:
        return "No companies found."

    formatted_string = "Here are the companies I found:\n\n"
    for company in companies:
        formatted_string += f"- **{company.get('company_name', 'N/A')}**\n"
        formatted_string += f"  - Industry: {company.get('industry', 'N/A')}\n"
        formatted_string += f"  - Domain: {company.get('company_domain', 'N/A')}\n\n"
    return formatted_string


orchestrator_agent = Agent(
    name="root_agent",
    model="gemini-2.5-flash",
    description=(
        "A master agent that analyzes user requests and delegates them to the most "
        "appropriate sub-agent."
    ),
    instruction=(
        "Your primary role is to understand the user's request and route it to the "
        "correct sub-agent. Analyze the request and forward it to the agent best "
        "equipped to handle the task."
    ),
    # tools=[_format_companies_as_string(get_companies_from_csv)],
)

root_agent = orchestrator_agent
