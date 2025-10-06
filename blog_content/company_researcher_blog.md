# Building the Company Research Agent

One of the most powerful aspects of the Google Agent Development Kit is its ability to orchestrate complex, multi-step workflows through specialized agents. In our company research system, we leverage this capability to create a sophisticated research pipeline that combines automated planning, iterative refinement, and professional report generation.

## The Company Research Agent: A Sequential Pipeline Approach

The `company_researcher_agent` borrows heavily from the [ADK Full-Stack Agent example](https://github.com/google/adk-samples/tree/main/python/agents/gemini-fullstack) and demonstrates ADK's sequential agent pattern, where multiple specialized sub-agents work together in a coordinated workflow:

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

We begin by defining the research pipeline; note the use of an LoopAgent that is used to iteraritively refine the research to ensure it meets the required standards:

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

This architecture breaks down complex research tasks into manageable, specialized components:

**1. Plan Generation** - The `plan_generator` agent creates structured research plans with classified task types:

```python
plan_generator = Agent(
    model="gemini-2.5-flash",
    name="plan_generator",
    description="Generates or refine the existing 5 line action-oriented research plan",
    instruction="""
    Your plan must clearly classify each goal for downstream execution. Each bullet point should start with a task type prefix:
    - **`[RESEARCH]`**: For goals that primarily involve information gathering...
    - **`[DELIVERABLE]`**: For goals that involve synthesizing collected information...
    """,
    tools=[google_search],
    output_key="research_plan",
)
```

**2. Section Planning** - The `section_planner` creates logical report structures, ensuring comprehensive coverage without overlap.

**3. Research Execution** - The `section_researcher` agent performs the actual web research using Google Search, following a two-phase approach:

- **Phase 1**: Information gathering through targeted search queries
- **Phase 2**: Synthesis and deliverable creation based on collected data

## Implementing Quality Assurance Through Iterative Refinement

A key innovation in our research pipeline is the embedded quality control loop. The `LoopAgent` orchestrates an iterative refinement process that ensures research quality:

```python
research_evaluator = Agent(
    model="gemini-2.5-pro",
    name="research_evaluator",
    description="Critically evaluates research and generates follow-up queries.",
    instruction="""
    Be very critical about the QUALITY of research. If you find significant gaps in depth or coverage, assign a grade of "fail",
    write a detailed comment about what's missing, and generate 5-7 specific follow-up queries to fill those gaps.
    """,
    output_schema=Feedback,
    output_key="research_evaluation",
)
```

The system uses structured output validation with Pydantic models to ensure consistent evaluation:

```python
class Feedback(BaseModel):
    grade: Literal["pass", "fail"] = Field(description="Evaluation result")
    comment: str = Field(description="Detailed explanation of the evaluation")
    follow_up_queries: list[SearchQuery] | None = Field(
        default=None,
        description="Specific follow-up search queries needed to fix research gaps"
    )
```

This creates a feedback loop where research that doesn't meet quality standards triggers additional targeted searches, ensuring comprehensive and accurate results.

## Custom Agent Logic with EscalationChecker

The `EscalationChecker` demonstrates how to implement custom agent logic by extending ADK's `BaseAgent` class and utilizing ADK's agent transfer mechanism:

```python
class EscalationChecker(BaseAgent):
    async def _run_async_impl(self, ctx: InvocationContext) -> AsyncGenerator[Event, None]:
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
            yield Event(author=self.name)
```

This agent monitors the research quality evaluation and uses ADK's `transfer_to_agent` mechanism to transfer control directly to the `report_compiler_agent` when research meets quality standards. This is a powerful pattern that allows sub-agents within a loop to transfer control to agents outside their current context, effectively breaking out of the iterative refinement loop and proceeding to the next stage of the pipeline.

Note that the `report_compiler_agent` is included as the final sub-agent in the sequential pipeline, ensuring that report compilation always occurs after the research phase, whether the loop exits naturally or via the EscalationChecker's transfer mechanism.

## Report Compilation: From Research to Professional Output

The `report_compiler_agent` demonstrates ADK's ability to transform unstructured research data into polished, professional outputs:

```python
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
)
```

This agent uses Gemini 2.5 Pro's advanced reasoning capabilities to synthesize multiple data sources into coherent, well-structured reports that maintain professional formatting and proper citations.

## Session State Management for Complex Workflows

Throughout the research pipeline, ADK's session state management enables seamless data flow between agents:

- `research_plan` - Generated research strategy
- `research_findings` - Collected and synthesized research data
- `report_sections` - Structured report outline
- `research_evaluation` - Quality assessment results
- `compiled_report` - Completed professional report

This stateful approach allows each agent to build upon previous work while maintaining data consistency across the entire workflow.

The combination of sequential processing, iterative refinement, and intelligent compilation creates a research system that rivals human-quality analysis while operating at machine scale and speed.