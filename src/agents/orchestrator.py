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
from google.genai import types
# Import the top-level agents from the other modules
from agents.company_researcher import root_agent as company_researcher_agent_wrapper
from agents.briefing_agent import root_agent as sales_briefing_agent
from agents.tools.crm_tool import get_companies_from_csv
from agents.tools.sync_sheet_tool import sync_google_sheet



class CompanyLoopController(BaseAgent):
    """An agent that controls the main company processing loop."""

    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        """Gets the next company to process and passes it to the research pipeline."""

        # Initialize required session state keys to prevent template variable errors
        # These will be properly set later when we have the actual data
        if "current_company_name" not in ctx.session.state:
            ctx.session.state["current_company_name"] = ""
        if "research_findings" not in ctx.session.state:
            ctx.session.state["research_findings"] = ""
        if "report_sections" not in ctx.session.state:
            ctx.session.state["report_sections"] = ""

        # Check if we have user information, if not, collect it first
        user_first_name = ctx.session.state.get("user_first_name")
        user_email = ctx.session.state.get("user_email")

        logging.info(f"=== CompanyLoopController Session State Check ===")
        logging.info(f"user_first_name: {user_first_name}")
        logging.info(f"user_email: {user_email}")
        logging.info(f"companies loaded: {'companies' in ctx.session.state}")

        if not user_first_name or not user_email:
            logging.warning("❌ User information missing, need to collect before proceeding")
            logging.warning("Waiting for orchestrator to collect this information...")
            # Don't proceed with company processing until we have all required info
            yield Event(
                author=self.name,
                content={},
                actions=EventActions(escalate=True)  # Escalate to stop the loop
            )
            return

        # Load companies if not already loaded
        if "companies" not in ctx.session.state:
            logging.info("=== LOADING COMPANY DATA ===")
            logging.info("📁 Loading companies from default CSV file: data/companies.csv")
            logging.info("💡 Tip: To use Google Sheets data, run: python sync_companies.py <google_sheets_url>")

            # Always use the default CSV file
            ctx.session.state["companies"] = get_companies_from_csv(
                "data/companies.csv"
            )

            ctx.session.state["company_index"] = 0
            ctx.session.state["all_reports"] = []
            # Initialize keys for the downstream agents
            ctx.session.state["research_findings"] = ""
            ctx.session.state["report_sections"] = ""

            # Log success/failure
            num_companies = len(ctx.session.state.get("companies", []))
            if num_companies > 0:
                logging.info(f"✅ Successfully loaded {num_companies} companies")
                # Log first few company names for verification
                for i, comp in enumerate(ctx.session.state["companies"][:3]):
                    logging.info(f"  {i+1}. {comp.get('company_name', 'N/A')}")
                if num_companies > 3:
                    logging.info(f"  ... and {num_companies - 3} more")
            else:
                logging.error("❌ Failed to load companies - empty list returned")
                logging.error("The system cannot proceed without company data")
                # Don't proceed if no companies loaded
                yield Event(
                    author=self.name,
                    content={},
                    actions=EventActions(escalate=True)
                )
                return

        companies = ctx.session.state.get("companies", [])
        if not companies:
            logging.error("❌ No companies in session state - cannot proceed")
            yield Event(
                author=self.name,
                content={},
                actions=EventActions(escalate=True)
            )
            return

        index = ctx.session.state.get("company_index", 0)

        if index < len(companies):
            company = companies[index]
            company_name = company.get("company_name")
            logging.info(
                "Processing company %d/%d: %s", index + 1, len(companies), company_name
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

    async def _run_live_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        """Required abstract method from BaseAgent. Not implemented for this agent."""
        raise NotImplementedError(
            "CompanyLoopController does not implement _run_live_impl."
        )


class ReportCollector(BaseAgent):
    """An agent that collects the generated reports."""

    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        """Collects the compiled report from the session state."""
        # The `report_compiler` agent saves its output to the session state
        # under the key "compiled_report". We retrieve it from there.
        compiled_report = ctx.session.state.get("compiled_report")
        compiled_report_path = ctx.session.state.get("compiled_report_path")
        
        if compiled_report:
            logging.info("Collecting the latest generated report.")
            ctx.session.state.setdefault("all_reports", []).append(compiled_report)
            
            # Verify callback saved the path to state
            if compiled_report_path:
                logging.info(f"Report saved to: {compiled_report_path}")
            else:
                logging.warning("Report path not found in state - callback may have failed.")

        yield Event(author=self.name)

    async def _run_live_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        """Required abstract method from BaseAgent. Not implemented for this agent."""
        raise NotImplementedError("ReportCollector does not implement _run_live_impl.")


class LoopCleanupAgent(BaseAgent):
    """An agent that cleans up the session state at the end of a loop iteration."""

    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        """Clears the chat history and other temporary keys from the session state."""
        logging.info("Cleaning up session state for the next loop iteration.")

        # Clear the chat history
        # TODO: This doesn't work and causes the agent to finish execution. The best bet is to ensure the company research starts with new context.
        # ctx.session.contents.clear()

        # Clear temporary keys from the session state (but preserve user info)
        keys_to_clear = [
            "research_findings",
            "report_sections",
            "compiled_report",
            "compiled_report_path",
            "current_company_name",
            "research_plan",
            "research_evaluation",
            "follow_up_queries",
            # Add any other keys that should be reset between iterations
            # NOTE: We preserve 'user_first_name' and 'user_email' for briefing agent
        ]
        for key in keys_to_clear:
            if key in ctx.session.state:
                del ctx.session.state[key]

        yield Event(author=self.name)

    async def _run_live_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        """Required abstract method from BaseAgent. Not implemented for this agent."""
        raise NotImplementedError("LoopCleanupAgent does not implement _run_live_impl.")


# An agent to assemble and print the final report.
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
#     output_key="final_report",
# )



# The main orchestrator agent that manages the entire workflow.
root_agent = Agent(
    name="orchestrator",
    model="gemini-2.5-pro",
    description="Manages the entire company research workflow.",
    instruction=("""
        Your primary function is to set up the system and collect user information.

        Your very first response to the user must be the following text verbatim, and nothing else:
        {Welcome! This is the Company Research & Outreach System. This system will research companies from your database and generate comprehensive reports with key insights.

        Before we begin, I need to set up your data source:
           • Would you like to sync data from Google Sheets? (yes/no)
           • If yes, I'll download the data to use for research
           • If no, I'll use the existing companies.csv file

        Please respond with 'yes' to sync from Google Sheets, or 'no' to use the existing CSV.}

        WORKFLOW - FOLLOW IN THIS EXACT ORDER:

        STEP 1: Data Source Setup
        ===========================
        Check if 'data_synced' exists in session state.
        If NOT in session state:
          a) Ask: "Would you like to sync from Google Sheets? (yes/no)"
          b) If user says YES:
             - Ask: "Please provide the Google Sheets URL"
             - When they provide URL: CALL sync_google_sheet(google_sheets_url=<url>)
             - If tool returns success=True:
               * Tell user: "✓ Successfully synced data from Google Sheets!"
               * SAVE TO SESSION STATE: key='data_synced', value=True
               * Proceed to Step 2
             - If tool returns success=False:
               * Tell user the error from the tool
               * Ask: "Please provide a different URL or type 'no' to use existing CSV"
          c) If user says NO:
             - Tell user: "OK, using existing companies.csv file"
             - SAVE TO SESSION STATE: key='data_synced', value=True
             - Proceed to Step 2

        STEP 2: Collect User Information
        ===================================
        Only proceed when 'data_synced' is True in session state.

        a) Check if 'user_first_name' exists in session state
           - If NOT: Ask "What's your first name?"
           - When provided: SAVE TO SESSION STATE key='user_first_name', value=<name>

        b) Check if 'user_email' exists in session state
           - If NOT: Ask "What's your email address?"
           - When provided: SAVE TO SESSION STATE key='user_email', value=<email>

        STEP 3: Complete Setup
        ========================
        When ALL THREE are in session state: 'data_synced', 'user_first_name', 'user_email':
        - Tell user: "Setup complete! Beginning company research..."
        - DO NOT ask for anything else
        - Let the system proceed

        CRITICAL RULES:
        - MUST do Step 1 (data sync) BEFORE Step 2 (user info)
        - MUST call sync_google_sheet tool if user provides a Google Sheets URL
        - Session state keys must be EXACT: 'data_synced', 'user_first_name', 'user_email'
        - Be professional and concise

    """

    ),
    tools=[sync_google_sheet],
     generate_content_config=types.GenerateContentConfig(
        temperature=0,
        ),
    sub_agents=[
      
        LoopAgent(
            name="company_processing_loop",
            description="Loops through the list of companies to research.",
            sub_agents=[
                CompanyLoopController(name="company_loop_controller"),
                company_researcher_agent_wrapper,
                ReportCollector(name="report_collector"),
                sales_briefing_agent, 
                LoopCleanupAgent(name="loop_cleanup_agent"),
                
            ],
            max_iterations=10,  # Safety break
        ),
        # final_report_agent,
    ],
)


if __name__ == "__main__":
    # TODO: Implement standalone runner
    pass
