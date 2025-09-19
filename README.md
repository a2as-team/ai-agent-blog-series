# Google Agent Development Kit (ADK) Project

This project is set up for developing agents using the Google Agent Development Kit (ADK).

## [Open in Firebase Studio](https://studio.firebase.google.com/import?url=https://github.com/mayopepe/ai-agent-blog-series)

This project works in Firebase Studio, simply click the button below:
[![Open in Firebase Studio](https://camo.githubusercontent.com/7a349c395a3a2a9050cc583b82b267a1d6ed7d62240f4e6f86753b5dfa157bf6/68747470733a2f2f63646e2e666972656261736573747564696f2e6465762f62746e2f6f70656e5f6461726b5f33324032782e706e67)](https://studio.firebase.google.com/import?url=https://github.com/mayopepe/ai-agent-blog-series)

## Getting Started

This project uses Poetry for dependency management and packaging.

1.  **Install Poetry**: If you don't have Poetry installed, follow the official installation guide: [https://python-poetry.org/docs/#installation](https://python-poetry.org/docs/#installation)

2.  **Install Dependencies**: Navigate to the project root directory in your terminal and run:

```bash
$ poetry install
```

3. **Create a  `.env` File:** Copy `agents/.sample.env` to `agents/.env` and edit it to include:
   - AI Studio API Key or Vertex AI project details
   - Google Sheets API credentials
   - Other required environment variables

```bash
# USING VERTEX AI? 
# If so, change to TRUE and edit the GOOGLE_CLOUD_PROJECT and GOOGLE_CLOUD_LOCATION variables.
# Otherwise, change to FALSE and add your GOOGLE_API_KEY.
export GOOGLE_GENAI_USE_VERTEXAI=FALSE

# GOOGLE AI STUDIO API KEY
export GOOGLE_API_KEY=PASTE_YOUR_ACTUAL_API_KEY_HERE

# VERTEX AI
export GOOGLE_CLOUD_PROJECT=PASTE_YOUR_ACTUAL_PROJECT_ID
export GOOGLE_CLOUD_LOCATION=us-central1

# GOOGLE SHEETS API
export API_KEY=YOUR_GOOGLE_SHEETS_API_KEY
export SPREADSHEET_ID=YOUR_SPREADSHEET_ID
export SERVICE_ACCOUNT_FILE=path/to/service-account.json
```

4. **Set up Google Sheets Integration**

To use the CRM tools with Google Sheets:

a. **For Read-Only Operations**:
   - Create a Google Cloud project
   - Enable the Google Sheets API
   - Create an API key
   - Add the API key to your `.env` file

b. **For Write Operations** (Required for updating sheets):
   - Create a service account in Google Cloud Console
   - Download the JSON key file
   - Place the key file in the project or update SERVICE_ACCOUNT_FILE path
   - Share your target Google Sheet with the service account email
   - Required scopes: `https://www.googleapis.com/auth/spreadsheets`

5. **Run ADK:**
**Via Make**
```bash
# With live reloading...
$ make run-dev

# Without live reloading...
$ make run
```

**Run via Poetry**
```bash
$ poetry env activate
$ adk web ./src

or

$ poetry run adk web ./src

or
# With live reloading...
$ poetry run adk web ./src --reload_agents
```

## Sample Usage

### Basic Company Research
Once ADK web is running, use chat to research a company. For example: "Research cursor.com"

### CRM Tools Usage
The project includes CRM tools for managing company data through CSV files and Google Sheets:

```python
# Reading from CSV
from src.agents.tools.crm_tool import get_companies_from_csv

# Read all companies
companies = get_companies_from_csv()

# Read from specific CSV file
companies = get_companies_from_csv("path/to/companies.csv")

# Working with Google Sheets
from src.agents.tools.crm_tool import (
    read_companies_from_sheet,
    write_companies_to_sheet,
    append_companies_to_sheet
)

# Read from Google Sheet
companies = read_companies_from_sheet(
    spreadsheet_id="your-spreadsheet-id",
    api_key="your-api-key"  # Optional if set in .env
)

# Write to Google Sheet (requires service account)
success = write_companies_to_sheet(
    companies=[{"company_id": "1", "company_name": "Test Co"}],
    spreadsheet_id="your-spreadsheet-id",
    credentials_path="path/to/service-account.json"
)

# Append to Google Sheet (requires service account)
success = append_companies_to_sheet(
    companies=[{"company_id": "2", "company_name": "New Co"}],
    spreadsheet_id="your-spreadsheet-id",
    credentials_path="path/to/service-account.json"
)
```

## Running Tests

To run the tests:

```bash
# Run all tests
$ poetry run pytest

# Run specific test file
$ poetry run pytest tests/test_crm_tool.py

# Run with verbose output
$ poetry run pytest -v
```

## Learn More
* [Google Agent Development Kit Documentation](https://google.github.io/adk-docs)
* [Google Sheets API Documentation](https://developers.google.com/sheets/api)
* [Google Cloud Service Accounts](https://cloud.google.com/iam/docs/service-accounts)