CRM tool test harness

This folder contains a small CLI script `test_agent.py` that exercises the helper
functions in `agents.tools.crm_tool` without needing the full agent runtime.

Examples:

Show 3 companies from the project's data/companies.csv:

```bash
python3 test_agent.py list --count 3
```

Lookup a company by id:

```bash
python3 test_agent.py dict --lookup 2
```

Stream rows lazily (first 5 by default):

```bash
python3 test_agent.py stream --count 5
```

Attempt to read from Google Sheets (requires service account credentials and
spreadsheet id):

```bash
python3 test_agent.py sheets --credentials path/to/sa.json --spreadsheet SPREADSHEET_ID
```

Notes:
- The script defaults to the repository `data/companies.csv` when no `--csv`
  argument is provided.
- Google Sheets integration requires `google-api-python-client` and
  `google-auth` packages; the script will print an error if those are missing.
