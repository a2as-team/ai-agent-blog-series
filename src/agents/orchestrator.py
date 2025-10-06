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
from agents.company_researcher import root_agent as company_researcher_agent
from agents.briefing_agent import root_agent as sales_briefing_agent
from agents.tools.crm_tool import get_companies_from_csv


# class UserInfoCollector(Agent):
#     """An agent that collects and stores user information in session state."""
    
#     def __init__(self):
#         super().__init__(
#             name="user_info_collector",
#             model="gemini-2.5-flash",
#             instruction="""
#             You are responsible for collecting user information and storing it in session state.
            
#             Your job is to:
#             1. Check if 'user_first_name' and 'user_email' already exist in session state
#             2. If both exist, confirm and proceed
#             3. If either is missing, collect the missing information from the user
#             4. Save the information using these exact session state keys:
#                - 'user_first_name': Store the user's first name
#                - 'user_email': Store the user's email address
            
#             IMPORTANT BEHAVIOR:
#             - Always check session state first before asking for information
#             - Only ask for information that's actually missing
#             - Save responses immediately to session state
#             - Confirm when information has been saved
#             - Be professional and concise
            
#             Example flow:
#             - If no info: "I need your first name and email. Please provide your first name:"
#             - After getting name: "Thanks! Now your email address:"
#             - After getting email: "Perfect! Information saved. Proceeding with company research."
#             - If info exists: "I have your information on file. Proceeding with research."
#             """,
#         )


class CompanyLoopController(BaseAgent):
    """An agent that controls the main company processing loop."""

    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        """Gets the next company to process and passes it to the research pipeline."""
        
        # Check if we have user information, if not, collect it first
        user_first_name = ctx.session.state.get("user_first_name")
        user_email = ctx.session.state.get("user_email")
        
        if not user_first_name or not user_email:
            logging.info("User information missing, need to collect first name and email")
            # Don't proceed with company processing until we have user info
            yield Event(
                author=self.name,
                content={}
            )
        else:
            logging.info(f"User information available: {user_first_name}, {user_email}")
            # Proceed with company processing
            
        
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
        if compiled_report:
            logging.info("Collecting the latest generated report.")
            ctx.session.state.setdefault("all_reports", []).append(compiled_report)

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
final_report_agent = Agent(
    name="final_report_agent",
    model="gemini-2.5-pro",
    instruction=(
        "You have been provided with a series of research reports in the session state "
        "under the key 'all_reports'. Your task is to assemble these individual reports "
        "into a single, cohesive final document. Each individual report should be "
        "clearly separated with a heading. Print the final, complete report to the console. "
        "This is your only output."
    ),
    output_key="final_report",
)



# The main orchestrator agent that manages the entire workflow.
root_agent = Agent(
    name="orchestrator",
    model="gemini-2.5-pro",
    description="Manages the entire company research workflow.",
    instruction=("""
        Your primary function is to greet the user and collect their name and email.
        Your very first response to the user must be the following text verbatim, and nothing else:
        {Welcome! This is the Company Research & Outreach System. This system will research companies from your database and generate comprehensive reports with key insights.
        Before we begin, I need to collect some information from you:
           1. Please provide your first name
           2. Please provide your email address
        Once I have your information, I will proceed to research the companies and generate reports for you.}
                 
        You are responsible for collecting user information and storing it in session state.
            
            Your job is to:
            1. Check if 'user_first_name' and 'user_email' already exist in session state
            2. If both exist, confirm and proceed
            3. If either is missing, collect the missing information from the user
            4. Save the information using these exact session state keys:
               - 'user_first_name': Store the user's first name
               - 'user_email': Store the user's email address
            
            IMPORTANT BEHAVIOR:
            - Always check session state first before asking for information
            - Only ask for information that's actually missing
            - Save responses immediately to session state
            - Confirm when information has been saved
            - Be professional and concise
            
            Example flow:
            - If no info: "I need your first name and email. Please provide your first name:"
            - After getting name: "Thanks! Now your email address:"
            - After getting email: "Perfect! Information saved. Proceeding with company research."
            - If info exists: "I have your information on file. Proceeding with research."
        
    """
       
    ),
     generate_content_config=types.GenerateContentConfig(
        temperature=0,
        ),
    sub_agents=[
      
        LoopAgent(
            name="company_processing_loop",
            description="Loops through the list of companies to research.",
            sub_agents=[
                CompanyLoopController(name="company_loop_controller"),
                company_researcher_agent,
                ReportCollector(name="report_collector"),
                sales_briefing_agent, 
                LoopCleanupAgent(name="loop_cleanup_agent"),
                
            ],
            max_iterations=10,  # Safety break
        ),
        final_report_agent,
    ],
)


if __name__ == "__main__":
    # TODO: Implement standalone runner
    pass
