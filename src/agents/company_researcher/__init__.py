"""
Company Researcher module.
"""

from agents.company_researcher import company_researcher

company_researcher_agent = company_researcher.company_researcher_agent
company_researcher_agent_wrapper = company_researcher.company_researcher_agent_wrapper

root_agent = company_researcher_agent_wrapper
