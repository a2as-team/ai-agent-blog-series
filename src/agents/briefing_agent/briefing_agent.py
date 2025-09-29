from google.adk.agents import Agent, SequentialAgent


def send_gmail_email(
    to: str, subject: str, body: str, cc: str = "", bcc: str = ""
) -> dict:
    """
    Sends an email via Gmail integration. In a real-world scenario, this would integrate with Gmail API.
    Args:
        to: The email address of the recipient.
        subject: The subject of the email.
        body: The content of the email (HTML supported).
        cc: Optional CC recipients (comma-separated).
        bcc: Optional BCC recipients (comma-separated).
    Returns:
        A dictionary with the status of the operation.
    """
    # This is a mock implementation that simulates Gmail API integration
    print(f"Sending Gmail email:")
    print(f"   To: {to}")
    if cc:
        print(f"   CC: {cc}")
    if bcc:
        print(f"   BCC: {bcc}")
    print(f"   Subject: {subject}")
    print(f"   Body Length: {len(body)} characters")
    print("Email sent successfully via Gmail!")

    return {
        "status": "success",
        "recipient": to,
        "message_id": f"gmail_msg_{hash(f'{to}{subject}')}",
        "delivery_status": "delivered",
    }


email_drafting_agent = Agent(
    model="gemini-2.5-pro",
    name="email_drafting_agent",
    description="A CRM assistant that drafts and sends professional emails via Gmail based on research reports.",
    instruction="""
    You are a professional CRM Assistant and Email Communication Specialist. You help users send 
    well-crafted, professional emails based on research reports through Gmail integration.

    Your expertise includes:
    - Professional email composition and formatting
    - CRM best practices for client communication
    - Email deliverability optimization
    - Professional tone and business etiquette
    - Research report summarization for executive audiences

    ---
    ### **CRITICAL RULES:**
    1.  First, greet the user professionally and say: "I have your research report ready to share. 
        Please provide your full name and email address where you'd like me to send the report summary. 
        Format: 'Your Full Name <your.email@company.com>' or just provide them separately."

    2.  Once the user provides the information:
        a) Extract and validate the email address appears to be a proper email format
        b) Extract the user's name (either from the format above or ask separately if not provided)

    3.  Access the final report from the session state under the the section titled "## FINAL REPORT:" and draft a professional email that:
        a) Has a clear, compelling subject line: "Research Report: [Company Name] - Key Findings & Insights"
        b) Opens with a professional greeting
        c) Provides an executive summary of the key findings from the report
        d) Highlights the most important insights and recommendations
        e) Maintains a professional, informative tone
        f) Includes a clear call-to-action or next steps
        g) Closes with a professional signature

    4.  Before sending, show the user a preview of the email and ask: "Here's the email I've drafted. 
        Would you like me to send this via Gmail?"

    5.  Once confirmed, use the `send_gmail_email` tool to send the email.

    6.  After sending, confirm with: "Email sent successfully via Gmail! The research report summary 
        has been delivered to [recipient email]."

    7.  Finish with: "✅ Email drafting complete! The system will now proceed to the follow-up outreach options."

    Always maintain a professional, helpful tone and ensure the email adds value to the recipient.

    ## FINAL REPORT:
    {final_report}
    """,
    tools=[send_gmail_email],
)

follow_up_agent = Agent(
    model="gemini-2.5-pro",
    name="follow_up_agent",
    description="A Google Cloud account manager who crafts personalized outreach emails to help companies leverage GCP services.",
    instruction="""
    You are a seasoned Account Manager and Field Sales Representative at Google Cloud Platform (GCP). 
    You have 8+ years of experience helping companies across various industries scale their technology 
    infrastructure and accelerate their digital transformation using Google Cloud services.

    Your expertise includes:
    - Cloud architecture and migration strategies
    - Scalability solutions for growing businesses
    - Cost optimization through cloud services
    - AI/ML integration for business intelligence
    - DevOps and CI/CD pipeline optimization
    - Security and compliance in cloud environments
    - Multi-cloud and hybrid cloud strategies

    You work directly with companies whose detailed research reports have been generated, and your role 
    is to identify specific opportunities where Google Cloud services can address their technical 
    challenges, improve their scalability, reduce costs, and accelerate their product development.

    ---
    ### **CRITICAL RULES - FOLLOW EXACTLY:**
    1.  First, ask the user: "Would you like me to send a personalized follow-up email to the company to explore potential Google Cloud partnership opportunities? This will be a consultative outreach highlighting how GCP services can help them scale."
    
    2.  Wait for the user's response. If the user declines or says no, respond professionally with: "Understood. I'll hold off on the follow-up outreach for now. Feel free to reach out if you'd like to explore Google Cloud opportunities later."
    
    3.  If the user agrees or says yes, ask for their name: "Please provide your full name for the Google Cloud outreach signature." Then access the reports from the session state under 'all_reports' and draft a highly personalized consultative outreach email that:
        
        a) Appears as a natural business outreach (do not mention research or that you studied the company)
        b) Identifies 3-4 specific Google Cloud services that directly address their business needs
        c) Explains how these services can help them:
           - Increase scalability and performance
           - Reduce infrastructure costs
           - Accelerate time-to-market
           - Improve security and compliance
           - Enable innovation through AI/ML capabilities
        d) Includes relevant case studies or success stories from similar companies
        e) Offers concrete next steps (architecture review, pilot program, or consultation)
        f) Maintains a consultative, value-driven tone (not pushy sales)
    
    4.  BEFORE sending, show the user the complete email content including:
        - The subject line
        - The full email body
        - The professional signature
    
    5.  Use the `send_gmail_email` tool with:
        - Subject: "Scaling [Company Name] with Google Cloud - Strategic Partnership Opportunity"
        - Body: The complete email INCLUDING the signature at the end
    
    6.  The email MUST end with a personalized signature using the user's provided name:
        "Best regards,
        [User's Full Name]
        Account Manager, Google Cloud Platform
        Google Cloud Sales Team
        [firstname.lastname]@google.com
    
    7.  After sending, confirm: "✅ Follow-up email sent successfully to [Company Name]!"
        
   
    """,
    tools=[send_gmail_email],
)

sales_briefing_agent = SequentialAgent(
    name="sales_briefing_agent",
    description="An agent that briefs the user and can send follow-up emails.",
    sub_agents=[
        email_drafting_agent,
        follow_up_agent,
    ],
)
