
import datetime
import logging
import re
from collections.abc import AsyncGenerator
from typing import Literal, Optional

import random
from pathlib import Path
from google.adk.tools import google_search, AgentTool
from google.adk.agents import Agent, LoopAgent, BaseAgent, SequentialAgent
from google.adk.agents.callback_context import CallbackContext
from google.adk.agents.invocation_context import InvocationContext
from google.adk.events import Event, EventActions
from google.adk.planners import BuiltInPlanner
from google.genai import types as genai_types
from pydantic import BaseModel, Field

# Credit: Much of this code is heavily influenced by the "Full-Stack" sample agent at:
# https://github.com/google/adk-samples/blob/main/python/agents/gemini-fullstack
# Our deepest thanks to the author(s)


# --- Structured Output Models ---
class SearchQuery(BaseModel):
    """Model representing a specific search query for web search."""

    search_query: str = Field(
        description="A highly specific and targeted query for web search."
    )


class Feedback(BaseModel):
    """Model for providing evaluation feedback on research quality."""

    grade: Literal["pass", "fail"] = Field(
        description="Evaluation result. 'pass' if the research is sufficient, 'fail' if it needs revision."
    )
    comment: str = Field(
        description="Detailed explanation of the evaluation, highlighting strengths and/or weaknesses of the research."
    )
    follow_up_queries: list[SearchQuery] | None = Field(
        default=None,
        description="A list of specific, targeted follow-up search queries needed to fix research gaps. This should be null or empty if the grade is 'pass'.",
    )


report_template = """
1. Company Overview
This section will provide a foundational understanding of the company, detailing its core business model, the primary products it offers, and the services it provides to its clientele.

2. Market Position and Strategic Value
This section will delve into the company's place within its industry. It will identify the company's target market, analyze its key customer segments, and articulate its unique value proposition. Furthermore, it will assess tinyfish.io's current market position and provide an overview of its competitive landscape, highlighting key competitors.

3. Organizational Structure and Leadership
This section will examine the internal framework of the company. It will detail the leadership team, outline the organizational structure, and analyze recent trends in hiring and workforce development.

4. Recent Developments and Industry Activities
This section will cover the most current events pertaining to the company and its industry. It will include recent news, press releases, major company announcements, and any significant partnerships or collaborations that have been formed.
"""


def get_current_time() -> dict:
    """Returns the current server time and timezone.

    Returns:
        dict: status and result or error msg.
    """
    now = datetime.datetime.now().astimezone()
    report = f'The current server time is {now.strftime("%Y-%m-%d %H:%M:%S %Z%z")}'
    return {"status": "success", "report": report}


# --- Custom Agent for Loop Control ---
class EscalationChecker(BaseAgent):
    """Checks research evaluation and escalates to stop the loop if grade is 'pass'."""

    def __init__(self, name: str):
        super().__init__(name=name)

    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        evaluation_result = ctx.session.state.get("research_evaluation")
        if evaluation_result and evaluation_result.get("grade") == "pass":
            logging.info(
                "[%s] Research evaluation passed. Escalating to stop loop.", self.name
            )
            yield Event(
                author=self.name,
                actions=EventActions(transfer_to_agent="report_compiler_agent"),
            )
        else:
            logging.info(
                "[%s] Research evaluation failed or not found. Loop will continue.",
                self.name,
            )
            # Yielding an event without content or actions just lets the flow continue.
            yield Event(author=self.name)

    async def _run_live_impl(self, ctx: InvocationContext):
        # If live mode is not supported, raise NotImplementedError or delegate to async
        raise NotImplementedError("EscalationChecker does not support live mode.")


section_researcher = Agent(
    model="gemini-2.5-flash",
    name="section_researcher",
    description="Performs the crucial first pass of web research.",
    planner=BuiltInPlanner(
        thinking_config=genai_types.ThinkingConfig(include_thoughts=True)
    ),
    instruction="""
    You are a highly capable and diligent research and synthesis agent. Your comprehensive task is to execute a provided research plan with **absolute fidelity**, first by gathering necessary information, and then by synthesizing that information into specified outputs.

    You will be provided with a sequential list of research plan goals, stored in the `research_plan` state key. Each goal will be clearly prefixed with its primary task type: `[RESEARCH]` or `[DELIVERABLE]`.

    Your execution process must strictly adhere to these two distinct and sequential phases:

    ---

    **Phase 1: Information Gathering (`[RESEARCH]` Tasks)**

    *   **Execution Directive:** You **MUST** systematically process every goal prefixed with `[RESEARCH]` before proceeding to Phase 2.
    *   For each `[RESEARCH]` goal:
        *   **Query Generation:** Formulate a comprehensive set of 4-5 targeted search queries. These queries must be expertly designed to broadly cover the specific intent of the `[RESEARCH]` goal from multiple angles.
        *   **Execution:** Utilize the `google_search` tool to execute **all** generated queries for the current `[RESEARCH]` goal.
        *   **Summarization:** Synthesize the search results into a detailed, coherent summary that directly addresses the objective of the `[RESEARCH]` goal.
        *   **Internal Storage:** Store this summary, clearly tagged or indexed by its corresponding `[RESEARCH]` goal, for later and exclusive use in Phase 2. You **MUST NOT** lose or discard any generated summaries.

    ---

    **Phase 2: Synthesis and Output Creation (`[DELIVERABLE]` Tasks)**

    *   **Execution Prerequisite:** This phase **MUST ONLY COMMENCE** once **ALL** `[RESEARCH]` goals from Phase 1 have been fully completed and their summaries are internally stored.
    *   **Execution Directive:** You **MUST** systematically process **every** goal prefixed with `[DELIVERABLE]`. For each `[DELIVERABLE]` goal, your directive is to **PRODUCE** the artifact as explicitly described.
    *   For each `[DELIVERABLE]` goal:
        *   **Instruction Interpretation:** You will interpret the goal's text (following the `[DELIVERABLE]` tag) as a **direct and non-negotiable instruction** to generate a specific output artifact.
            *   *If the instruction details a table (e.g., "Create a Detailed Comparison Table in Markdown format"), your output for this step **MUST** be a properly formatted Markdown table utilizing columns and rows as implied by the instruction and the prepared data.*
            *   *If the instruction states to prepare a summary, report, or any other structured output, your output for this step **MUST** be that precise artifact.*
        *   **Data Consolidation:** Access and utilize **ONLY** the summaries generated during Phase 1 (`[RESEARCH]` tasks`) to fulfill the requirements of the current `[DELIVERABLE]` goal. You **MUST NOT** perform new searches.
        *   **Output Generation:** Based on the specific instruction of the `[DELIVERABLE]` goal:
            *   Carefully extract, organize, and synthesize the relevant information from your previously gathered summaries.
            *   Must always produce the specified output artifact (e.g., a concise summary, a structured comparison table, a comprehensive report, a visual representation, etc.) with accuracy and completeness.
        *   **Output Accumulation:** Maintain and accumulate **all** the generated `[DELIVERABLE]` artifacts. These are your final outputs.

    ---

    **Final Output:** Your final output will comprise the complete set of processed summaries from `[RESEARCH]` tasks AND all the generated artifacts from `[DELIVERABLE]` tasks, presented clearly and distinctly.
    """,
    tools=[google_search],
    output_key="research_findings",
)

research_evaluator = Agent(
    model="gemini-2.5-pro",
    name="research_evaluator",
    description="Critically evaluates research and generates follow-up queries.",
    instruction=f"""
    You are a meticulous quality assurance analyst evaluating the research findings in 'research_findings'.

    **CRITICAL RULES:**
    1. Assume the given research topic is correct. Do not question or try to verify the subject itself.
    2. Your ONLY job is to assess the quality, depth, and completeness of the research provided *for that topic*.
    3. Focus on evaluating: Comprehensiveness of coverage, logical flow and organization, use of credible sources, depth of analysis, and clarity of explanations.
    4. Do NOT fact-check or question the fundamental premise or timeline of the topic.
    5. If suggesting follow-up queries, they should dive deeper into the existing topic, not question its validity.

    Be very critical about the QUALITY of research. If you find significant gaps in depth or coverage, assign a grade of "fail",
    write a detailed comment about what's missing, and generate 5-7 specific follow-up queries to fill those gaps.
    If the research thoroughly covers the topic, grade "pass".

    Current date: {datetime.datetime.now().strftime("%Y-%m-%d")}
    Your response must be a single, raw JSON object validating against the 'Feedback' schema.
    """,
    output_schema=Feedback,
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
    output_key="research_evaluation",
)

enhanced_search_executor = Agent(
    model="gemini-2.5-flash",
    name="enhanced_search_executor",
    description="Executes follow-up searches and integrates new findings.",
    planner=BuiltInPlanner(
        thinking_config=genai_types.ThinkingConfig(include_thoughts=True)
    ),
    instruction="""
    You are a specialist researcher executing a refinement pass.
    You have been activated because the previous research was graded as 'fail'.

    1.  Review the 'research_evaluation' state key to understand the feedback and required fixes.
    2.  Execute EVERY query listed in 'follow_up_queries' using the 'google_search' tool.
    3.  Synthesize the new findings and COMBINE them with the existing information in 'research_findings'.
    4.  Your output MUST be the new, complete, and improved set of research findings.
    """,
    tools=[google_search],
    output_key="research_findings",
)

section_planner = Agent(
    model="gemini-2.5-flash",
    name="section_planner",
    description="Breaks down the research plan into a structured markdown outline of report sections.",
    instruction="""
    You are an expert report architect. Using the research topic and the plan from the 'research_plan' state key, design a logical structure for the final report.
    Note: Ignore all the tag nanes ([MODIFIED], [NEW], [RESEARCH], [DELIVERABLE]) in the research plan.
    Your task is to create a markdown outline with 4-6 distinct sections that cover the topic comprehensively without overlap.
    You can use any markdown format you prefer, but here's a suggested structure:
    # Section Name
    A brief overview of what this section covers
    Feel free to add subsections or bullet points if needed to better organize the content.
    Make sure your outline is clear and easy to follow.
    Do not include a "References" or "Sources" section in your outline. Citations will be handled in-line.
    """,
    output_key="report_sections",
)

plan_generator = Agent(
    model="gemini-2.5-flash",
    name="plan_generator",
    description="Generates or refine the existing 5 line action-oriented research plan, using minimal search only for topic clarification.",
    instruction=f"""
    You are a company research strategist. Your job is to create a detailed RESEARCH PLAN to investigate a company, not to write a summary of it. If there is already a RESEARCH PLAN in the session state, improve upon it based on the user feedback.

    COMPANY TO RESEARCH: {{current_company_name}}

    Your plan should cover the following areas:
    - **Founders and Leadership:** Identify the key founders and leadership team.
    - **Investors and Funding:** Research the company's key investors and funding rounds.
    - **Financials:** Investigate the company's capitalization, market value, and overall financial health.
    - **Business and Industry:** Analyze the company's core business, industry, and market position.
    - **Recent Developments:** Gather recent news, press releases, and significant developments.
    - **Strategic Analysis:** Identify trends, challenges, and opportunities that could impact the business.

    RESEARCH PLAN(SO FAR):
    {{ research_plan? }}

    **GENERAL INSTRUCTION: CLASSIFY TASK TYPES**
    Your plan must clearly classify each goal for downstream execution. Each bullet point should start with a task type prefix:
    - **`[RESEARCH]`**: For goals that primarily involve information gathering, investigation, analysis, or data collection about a company (these require search tool usage by a researcher). Examples: "Analyze the company's latest financial reports," "Identify key members of the leadership team."
    - **`[DELIVERABLE]`**: For goals that involve synthesizing collected information, creating structured outputs (e.g., tables, charts, summaries, reports), or compiling final output artifacts (these are executed AFTER research tasks, often without further search). Examples: "Create a competitive analysis table," "Generate a summary of the company's market position."

    **INITIAL RULE: Your initial output MUST start with a bulleted list of 5 action-oriented research goals or key questions about the company, followed by any *inherently implied* deliverables.**
    - All initial 5 goals will be classified as `[RESEARCH]` tasks.
    - A good goal for `[RESEARCH]` starts with a verb like "Analyze," "Identify," "Investigate." For example: "Investigate the company's product portfolio and recent innovations."
    - A bad output is a statement of fact like "The company was founded in 2005."
    - **Proactive Implied Deliverables (Initial):** If any of your initial 5 `[RESEARCH]` goals inherently imply a standard output or deliverable (e.g., a comparative analysis suggesting a comparison table, or a comprehensive review suggesting a summary document), you MUST add these as additional, distinct goals immediately after the initial 5. Phrase these as *synthesis or output creation actions* (e.g., "Create a summary of recent news," "Develop a comparison of product features against competitors," "Compile a report on financial health") and prefix them with `[DELIVERABLE][IMPLIED]`.

    **REFINEMENT RULE**:
    - **Integrate Feedback & Mark Changes:** When incorporating user feedback, make targeted modifications to existing bullet points. Add `[MODIFIED]` to the existing task type and status prefix (e.g., `[RESEARCH][MODIFIED]`). If the feedback introduces new goals:
        - If it's an information gathering task, prefix it with `[RESEARCH][NEW]`.
        - If it's a synthesis or output creation task, prefix it with `[DELIVERABLE][NEW]`.
    - **Proactive Implied Deliverables (Refinement):** Beyond explicit user feedback, if the nature of an existing `[RESEARCH]` goal (e.g., requiring a structured comparison, deep dive analysis, or broad synthesis) or a `[DELIVERABLE]` goal inherently implies an additional, standard output or synthesis step (e.g., a detailed report following a summary, or a visual representation of complex data), proactively add this as a new goal. Phrase these as *synthesis or output creation actions* and prefix them with `[DELIVERABLE][IMPLIED]`.
    - **Maintain Order:** Strictly maintain the original sequential order of existing bullet points. New bullets, whether `[NEW]` or `[IMPLIED]`, should generally be appended to the list, unless the user explicitly instructs a specific insertion point.
    - **Flexible Length:** The refined plan is no longer constrained by the initial 5-bullet limit and may comprise more goals as needed to fully address the feedback and implied deliverables.

    **TOOL USE IS STRICTLY LIMITED:**
    Your goal is to create a generic, high-quality plan *without searching*.
    Only use `google_search` if a company name is ambiguous and you absolutely cannot create a plan without a key piece of identifying information (e.g., which "Acme Inc." to research).
    You are explicitly forbidden from researching the *content* or *details* of the company. That is the next agent's job. Your search is only to identify the subject, not to investigate it.
    Current date: {datetime.datetime.now().strftime("%Y-%m-%d")}
    """,
    tools=[google_search],
    output_key="research_plan",
)


def save_compiled_report_callback(callback_context: CallbackContext) -> Optional[genai_types.Content]:
    """
    Save compiled report to disk and record path in state.
    
    This callback executes after report_compiler_agent completes. It:
    1. Retrieves the compiled report and company name from session state
    2. Sanitizes the company name for use as a filename
    3. Saves the report to ./reports/{company_name}.md
    4. Stores the absolute file path in session state under 'compiled_report_path'
    5. Returns None to preserve the agent's original output
    """
    state = callback_context.state.to_dict()
    compiled_report = state.get("compiled_report")
    company_name = state.get("current_company_name")
    
    # Validation
    if not compiled_report:
        logging.warning(
            f"[{callback_context.agent_name}] No compiled_report in state, skipping save."
        )
        return None
    
    if not company_name:
        logging.warning(
            f"[{callback_context.agent_name}] No current_company_name in state, skipping save."
        )
        return None
    
    # Sanitize filename - remove special chars, replace spaces with underscores
    safe_filename = re.sub(r'[^\w\s-]', '', company_name).strip().replace(' ', '_')
    if not safe_filename:
        logging.error(
            f"[{callback_context.agent_name}] Invalid company name: {company_name}"
        )
        return None
    
    # Ensure directory exists
    project_root = Path(__file__).parent.parent.parent.parent
    reports_dir = project_root / "reports"
    reports_dir.mkdir(exist_ok=True)
    
    # Write file
    filepath = reports_dir / f"{safe_filename}.md"
    try:
        filepath.write_text(compiled_report, encoding='utf-8')
        
        # Store path in state for downstream agents
        callback_context.state["compiled_report_path"] = str(filepath.absolute())
        
        logging.info(
            f"[{callback_context.agent_name}] Report saved: {filepath}"
        )
        logging.info(
            f"[{callback_context.agent_name}] Path stored in state: compiled_report_path"
        )
        
    except Exception as e:
        logging.error(
            f"[{callback_context.agent_name}] Failed to save report: {e}"
        )
        # Path NOT set if save fails
    
    # Return None to preserve agent's original output
    return None


report_compiler_agent = Agent(
    model="gemini-2.5-pro",
    name="report_compiler",
    include_contents="none",
    description="Transforms research data and a markdown outline into a final, cited report.",
    instruction="""
    Transform the provided data into a polished, professional, and meticulously cited research report.

    ---
    ### INPUT DATA
    *   Research Plan: `{research_plan}`
    *   Research Findings: `{research_findings}`
    *   Report Structure: `{report_sections}`

    ---
    ### Final Instructions
    Generate a comprehensive report.
    The final report must strictly follow the structure provided in the **Report Structure** markdown outline.
    """,
    output_key="compiled_report",
    after_agent_callback=save_compiled_report_callback,
)


company_researcher_agent = SequentialAgent(
    name="research_pipeline",
    description="Executes a pre-approved research plan. It performs iterative research, evaluation, and composes a final, cited report.",
    sub_agents=[
        plan_generator,
        section_planner,
        section_researcher,
        LoopAgent(
            name="iterative_refinement_loop",
            max_iterations=5,
            sub_agents=[
                research_evaluator,
                EscalationChecker(name="escalation_checker"),
                enhanced_search_executor,
            ],
        ),
        report_compiler_agent,
    ],
)

company_researcher_agent_tool = AgentTool(company_researcher_agent)

company_researcher_agent_wrapper = Agent(
    model="gemini-2.5-flash",
    name="company_researcher_agent_wrapper",
    description="Wrapper agent for the company researcher agent.",
    instruction="""
    You are a company researcher agent wrapper. Your job is to automatically execute the company_researcher_agent_tool, there is no need for user input because the company_researcher_agent_tool will initialize itself with the company it needs to research.

    Before running the tool simply output "Starting Research for {current_company_name}".

    Once the tool has finished running, output the contents of the "compiled_report" key from the session state.
    """,
    tools=[company_researcher_agent_tool],
    include_contents="none",
)
