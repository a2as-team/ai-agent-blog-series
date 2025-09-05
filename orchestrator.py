# orchestrator.py
# This script defines the OrchestratorAgent class, which manages the
# entire workflow for the Sales Intelligence Agent. It orchestrates
# calls to other specialized agents (CRM, Researcher, Compiler) to
# complete its tasks.
def get_customer_list_from_crm():
    """A placeholder function to simulate the CRM agent's output."""
    print("--> Simulating CRM Agent: Retrieving customer list...")
    # For the MVP, we are just returning a hardcoded list.
    # In the future, this will call Isaac's actual CRM agent component.
    customer_list = [
        {'company_name': 'Google', 'company_domain': 'google.com'},
        {'company_name': 'NVIDIA', 'company_domain': 'nvidia.com'},
        {'company_name': 'Anthropic', 'company_domain': 'anthropic.com'}
    ]
    return customer_list
def get_research_for_customer(customer):
    """Place holder for for the research agent """
    company_name=customer['company_name']
    print(f"Currently doing research on {company_name}....")
    # Simulating calling Luis's research agent tool.
    research_summary = f"""Research for {company_name}:
    * Funding News: {company_name} Just received xxM in funding.
    * Strategic Partnership: {company_name} has just announced Google Cloud as their preferred cloud provider,
    * News Announcement: {company_name} has a launch date set for early January 2026."""
    return research_summary
def compile_research_into_report(research_list):
    """Place Holder for compiler agent """
    print("currently compiling research on all the company in the list into a final report")
    final_report="\n \n".join(research_list)
    return final_report



class OrchestratorAgent:
    def __init__(self):
        """Initializes the Orchestrator Agent."""
        print("Orchestrator Agent initialized.")

    def run_workflow(self):
        """Runs the main workflow for the Sales Intelligence Agent."""
        print("Starting the agent workflow...")
        # Step 1 - Call the 'CRM' agent to get the customer list.
        customers=get_customer_list_from_crm()
        print(f"Found {len(customers)} customers to research.")
        # Step 2 - Loop through the list, passing each company to the 'Researcher' agent.
        company_research= []
        for customer in customers:
            research=get_research_for_customer(customer)
            company_research.append(research)
            print(research)
        # Step 3 - Take the research results and pass it to the 'Compiler' agent.
        final_report=compile_research_into_report(company_research)
        # Step 4 - Collect the final report and print it to the console.
        print("\n\n===== FINAL COMPILED REPORT =====\n")
        print(final_report)
        print("\nWorkflow complete.\n")


# This part allows you to run this file directly to test your code
if __name__ == "__main__":
    orchestrator = OrchestratorAgent()
    orchestrator.run_workflow()