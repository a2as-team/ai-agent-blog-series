# Building the Company Research Agent: Context Management at Scale

One of the most powerful aspects of the Google Agent Development Kit is its ability to orchestrate complex, multi-step workflows through specialized agents. In our company research system, we leverage this capability to create a sophisticated research pipeline that combines automated planning, iterative refinement, and professional report generationall while preventing the performance degradation known as "context rot."

## The Challenge: Context Rot in Multi-Agent Systems

When building agents that process multiple companies in a loop, a critical challenge emerges: **context accumulation**. Each research iteration generates a full conversation historysearch queries, results, evaluations, and refinements. Without proper isolation, this history compounds with each iteration:

- **Iteration 1**: Context window contains research for Company A (5,000 tokens)
- **Iteration 2**: Context window contains Company A + Company B (10,000 tokens)
- **Iteration 10**: Context window contains all previous companies (50,000+ tokens)

This accumulation leads to **context rot**a phenomenon where LLM performance degrades due to overly long or noisy context windows. Later companies receive degraded research quality, slower responses, and higher costs.

## The Company Research Agent: A Sequential Pipeline with Context Isolation

The `company_researcher_agent` demonstrates ADK's sequential agent pattern, where multiple specialized sub-agents work together in a coordinated workflow while maintaining clean context boundaries:

```mermaid
graph TD
    A[company_researcher_agent<br/>SequentialAgent] --> B[plan_generator]
    A --> C[section_planner]
    A --> D[section_researcher]
    A --> E[iterative_refinement_loop<br/>LoopAgent]
    A --> F[report_compiler_agent]

    E --> G[research_evaluator]
    E --> H[escalation_checker<br/>EscalationChecker]
    E --> I[enhanced_search_executor]

    H -.->|transfer_to_agent| F

    B --> |research_plan| C
    C --> |report_sections| D
    D --> |research_findings| G
    G --> |research_evaluation| H
    H --> |grade: pass| F
    H --> |grade: fail| I
    I --> |improved research_findings| G
    F --> |compiled_report| J[Final Output]

    style A fill:#e1f5fe
    style E fill:#fff3e0
    style H fill:#ffebee
    style F fill:#e8f5e8
```

The research pipeline is defined as follows:

```python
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
```

## The Solution: Strategic Context Isolation

To prevent context rot while maintaining data flow between agents, we employ two powerful ADK patterns:

### 1. Stateless Report Compilation with `include_contents='none'`

The `report_compiler_agent` is configured to operate as a **pure function**, isolating it from the verbose research conversation history:

```python
report_compiler_agent = Agent(
    model="gemini-2.5-pro",
    name="report_compiler",
    include_contents="none",  #  KEY: Prevents historical context rot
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
)
```

**How it works:**
- `include_contents='none'` prevents the agent from seeing any past conversation history
- The agent accesses only structured data from `session.state` (research_plan, research_findings, report_sections)
- This makes report compilation fast, deterministic, and immune to context bloat

### 2. The Wrapper Agent Pattern: Encapsulation for Iterative Workflows

When the research agent is called in a loop to process multiple companies, we use the **AgentTool + Wrapper** pattern to create complete context isolation between iterations:

```python
# Step 1: Wrap the research agent as a tool
company_researcher_agent_tool = AgentTool(company_researcher_agent)

# Step 2: Create a stateless wrapper agent
company_researcher_agent_wrapper = Agent(
    model="gemini-2.5-flash",
    name="company_researcher_agent_wrapper",
    description="Wrapper agent for the company researcher agent.",
    instruction="""
    You are a company researcher agent wrapper. Your job is to automatically execute
    the company_researcher_agent_tool. The tool will initialize itself with the company
    name from session state.

    Before running the tool, output "Starting Research for {current_company_name}".

    Once the tool has finished running, output the contents of the "compiled_report"
    key from the session state.
    """,
    tools=[company_researcher_agent_tool],
    include_contents="none",  #  KEY: Each iteration starts fresh
)
```

**How the wrapper pattern prevents context rot:**

1. **Encapsulation**: The `AgentTool` wrapper abstracts the entire research process (planning, searching, evaluating, compiling) into a single tool call
2. **History Isolation**: The parent orchestrator's conversation history only shows:
   - A single `FunctionCall` to the research tool
   - A single `FunctionResponse` with the final report
   - The internal research process (dozens of search queries, evaluations, refinements) is completely hidden
3. **Stateless Execution**: `include_contents='none'` ensures each company research starts with a clean slate
4. **Data-Only Communication**: Companies communicate via `session.state` (reading `current_company_name`, writing `compiled_report`), not via conversation history

### The Orchestrator: Processing Multiple Companies

The wrapper agent is invoked within a loop that processes multiple companies:

```python
root_agent = Agent(
    name="orchestrator",
    model="gemini-2.5-pro",
    description="Manages the entire company research workflow.",
    sub_agents=[
        LoopAgent(
            name="company_processing_loop",
            sub_agents=[
                CompanyLoopController(name="company_loop_controller"),
                company_researcher_agent_wrapper,  #  Wrapper provides isolation
                ReportCollector(name="report_collector"),
                sales_briefing_agent,
                LoopCleanupAgent(name="loop_cleanup_agent"),
            ],
            max_iterations=10,
        ),
    ],
)
```

**Loop execution flow:**
1. `CompanyLoopController` sets `current_company_name` in session state
2. `company_researcher_agent_wrapper` executes research with clean context
3. `ReportCollector` saves the compiled report
4. `sales_briefing_agent` generates outreach email
5. `LoopCleanupAgent` clears temporary state variables
6. Loop repeats for next company with **zero context accumulation**

## Context Isolation Architecture Comparison

| Without Isolation | With Wrapper Pattern |
|-------------------|---------------------|
| Context grows linearly with each company | Context remains constant per company |
| Company #10 sees history of 9 prior companies | Each company starts with clean context |
| Performance degrades over iterations | Consistent performance across all iterations |
| Risk of LLM confusion from unrelated history | Clear, focused context for each task |
| 50,000+ token context by iteration 10 | ~5,000 token context per iteration |

## Implementing Quality Assurance Through Iterative Refinement

Within each company's research, a quality control loop ensures comprehensive results:

```python
research_evaluator = Agent(
    model="gemini-2.5-pro",
    name="research_evaluator",
    description="Critically evaluates research and generates follow-up queries.",
    instruction="""
    Be very critical about the QUALITY of research. If you find significant gaps in
    depth or coverage, assign a grade of "fail", write a detailed comment about what's
    missing, and generate 5-7 specific follow-up queries to fill those gaps.
    """,
    output_schema=Feedback,
    output_key="research_evaluation",
)
```

The system uses structured output validation with Pydantic models:

```python
class Feedback(BaseModel):
    grade: Literal["pass", "fail"] = Field(description="Evaluation result")
    comment: str = Field(description="Detailed explanation of the evaluation")
    follow_up_queries: list[SearchQuery] | None = Field(
        default=None,
        description="Specific follow-up search queries needed to fix research gaps"
    )
```

This creates a feedback loop where research that doesn't meet quality standards triggers additional targeted searches, ensuring comprehensive and accurate results **within** each company's isolated context.

## Custom Agent Logic with EscalationChecker

The `EscalationChecker` demonstrates custom agent logic using ADK's agent transfer mechanism:

```python
class EscalationChecker(BaseAgent):
    async def _run_async_impl(self, ctx: InvocationContext) -> AsyncGenerator[Event, None]:
        evaluation_result = ctx.session.state.get("research_evaluation")
        if evaluation_result and evaluation_result.get("grade") == "pass":
            logging.info("[%s] Research evaluation passed. Escalating to stop loop.", self.name)
            yield Event(
                author=self.name,
                actions=EventActions(transfer_to_agent="report_compiler_agent"),
            )
        else:
            logging.info("[%s] Research evaluation failed or not found. Loop will continue.", self.name)
            yield Event(author=self.name)
```

This agent monitors research quality and uses `transfer_to_agent` to break out of the refinement loop when research meets standards, transferring control directly to report compilation.

## Session State Management for Complex Workflows

Throughout the research pipeline, ADK's session state management enables seamless data flow:

- `research_plan` - Generated research strategy
- `research_findings` - Collected and synthesized research data
- `report_sections` - Structured report outline
- `research_evaluation` - Quality assessment results
- `compiled_report` - Completed professional report

The `LoopCleanupAgent` ensures state hygiene between companies:

```python
class LoopCleanupAgent(BaseAgent):
    async def _run_async_impl(self, ctx: InvocationContext) -> AsyncGenerator[Event, None]:
        """Clears temporary keys from session state between iterations."""
        keys_to_clear = [
            "research_findings",
            "report_sections",
            "compiled_report",
            "current_company_name",
            "research_plan",
            "research_evaluation",
        ]
        for key in keys_to_clear:
            if key in ctx.session.state:
                del ctx.session.state[key]
        yield Event(author=self.name)
```

## Key Takeaways: Building Scalable Multi-Agent Systems

1. **Use `include_contents='none'`** for agents that should operate as stateless functions, relying only on structured data from `session.state`

2. **Employ the AgentTool + Wrapper pattern** when calling complex agents in loops to prevent context accumulation across iterations

3. **Separate concerns**: Use session state for data communication, not conversation history

4. **Clean up state** between loop iterations to prevent data leakage and maintain isolation guarantees

5. **Leverage structured outputs** (Pydantic models) for reliable inter-agent communication and quality control

The combination of sequential processing, iterative refinement within isolated contexts, and intelligent state management creates a research system that maintains consistent quality and performance regardless of scaleprocessing 1 company or 100 with the same efficiency.
