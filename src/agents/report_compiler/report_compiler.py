from google.adk.agents import Agent

report_compiler_agent = Agent(
    model="gemini-2.5-pro",
    name="report_composer",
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
    output_key="final_report",
)
