from typing import List, Dict
from google.adk.agents import Agent, SequentialAgent
from google.adk.tools import google_search, AgentTool
from agents.tools.crm_tool import get_companies_from_csv
from agents.company_researcher import company_researcher
from .report_compiler import report_compiler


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


orchestrator_agent = SequentialAgent(
    name="research_flow_agent",
    description="Executes a pre-approved research plan. It performs iterative research, evaluation, and composes a final, cited report.",
    sub_agents=[
        company_researcher.company_researcher_agent,
        report_compiler.report_compiler_agent,
    ],
)

root_agent = orchestrator_agent
