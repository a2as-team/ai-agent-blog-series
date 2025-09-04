# orchestrator.py

class OrchestratorAgent:
    def __init__(self):
        """Initializes the Orchestrator Agent."""
        print("Orchestrator Agent initialized.")

    def run_workflow(self):
        """Runs the main workflow for the Sales Intelligence Agent."""
        print("Starting the agent workflow...")

        # TODO: Step 1 - Call the 'CRM' agent to get the customer list.
        # TODO: Step 2 - Loop through the list, passing each company to the 'Researcher' agent.
        # TODO: Step 3 - Take the research results and pass it to the 'Compiler' agent.
        # TODO: Step 4 - Collect the final report and print it to the console.

        print("Workflow complete.")


# This part allows you to run this file directly to test your code
if __name__ == "__main__":
    orchestrator = OrchestratorAgent()
    orchestrator.run_workflow()