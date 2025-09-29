import logging
from collections.abc import AsyncGenerator

from google.adk.agents import (
    Agent,
    BaseAgent,
    LoopAgent,
    SequentialAgent,
)
from google.adk.agents.invocation_context import InvocationContext
from google.adk.events import Event, EventActions

# Import the top-level agents from the other modules
from agents.company_researcher import root_agent as company_researcher_agent
from agents.report_compiler import root_agent as report_compiler_agent
from agents.briefing_agent import root_agent as briefing_agent
from agents.tools.crm_tool import get_companies_from_csv


class CompanyLoopController(BaseAgent):
    """An agent that controls the main company processing loop."""

    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        """Gets the next company to process and passes it to the research pipeline."""
        if "companies" not in ctx.session.state:
            logging.info("First run, getting company list.")
            ctx.session.state["companies"] = get_companies_from_csv(
                "data/companies.csv"
            )
            ctx.session.state["company_index"] = 0
            ctx.session.state["all_reports"] = []
            # Initialize keys for the downstream agents
            ctx.session.state["research_findings"] = ""
            ctx.session.state["report_sections"] = ""

        companies = ctx.session.state["companies"]
        index = ctx.session.state.get("company_index", 0)

        if index < len(companies):
            company = companies[index]
            company_name = company.get("company_name")
            logging.info(
                f"Processing company {index + 1}/{len(companies)}: {company_name}"
            )

            # Update the index for the next iteration
            ctx.session.state["company_index"] = index + 1

            # SUGGESTION for src/agents/company_researcher/company_researcher.py:
            # The 'interactive_company_research_agent' is designed for user interaction.
            # For this automated loop, its instructions should be changed to use the
            # 'current_company_name' from the session state and call the plan_generator
            # tool immediately, without waiting for user approval.
            ctx.session.state["current_company_name"] = company_name
            yield Event(
                author=self.name,
                content={},
            )
        else:
            # No more companies to process, stop the loop
            logging.info("All companies processed. Stopping loop.")
            yield Event(author=self.name, actions=EventActions(escalate=True))


class ReportCollector(BaseAgent):
    """An agent that collects the generated reports."""

    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        """Collects the compiled report from the session state."""
        # The `report_compiler` agent saves its output to the session state
        # under the key "compiled_report". We retrieve it from there.
        compiled_report = ctx.session.state.get("compiled_report")
        if compiled_report:
            logging.info("Collecting the latest generated report.")
            ctx.session.state.setdefault("all_reports", []).append(compiled_report)

        yield Event(author=self.name)


# A sequential pipeline to run the research and then compile the report.
research_and_compile_pipeline = SequentialAgent(
    name="research_and_compile_pipeline",
    description="A pipeline that researches a company and then compiles a report on it.",
    sub_agents=[
        company_researcher_agent,
        report_compiler_agent,
    ],
)

# # An agent to assemble and print the final report.
# final_report_agent = Agent(
#     name="final_report_agent",
#     model="gemini-2.5-pro",
#     instruction=(
#         "You have been provided with a series of research reports in the session state "
#         "under the key 'all_reports'. Your task is to assemble these individual reports "
#         "into a single, cohesive final document. Each individual report should be "
#         "clearly separated with a heading. Print the final, complete report to the console. "
#         "This is your only output."
#     ),
# )

# The main orchestrator agent that manages the entire workflow.
root_agent = SequentialAgent(
    name="orchestrator",
    description="Manages the entire company research workflow including email briefings and follow-up outreach.",
    sub_agents=[
        LoopAgent(
            name="company_processing_loop",
            description="Loops through the list of companies to research.",
            sub_agents=[
                CompanyLoopController(name="company_loop_controller"),
                research_and_compile_pipeline,
                ReportCollector(name="report_collector"),
                briefing_agent,
            ],
            max_iterations=10,  # Safety break
        ),
    ],
)
