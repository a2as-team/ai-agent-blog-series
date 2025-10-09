"""
Tool for syncing Google Sheets to local CSV.
This tool can be used by the orchestrator agent.
"""

import logging
from agents.tools.crm_tool import sync_google_sheet_to_csv


def sync_google_sheet(google_sheets_url: str) -> dict:
    """
    Sync a Google Sheet to the local data/companies.csv file.

    This function downloads company data from a public Google Sheets URL
    and saves it to data/companies.csv.

    Args:
        google_sheets_url: The Google Sheets URL to sync from

    Returns:
        A dictionary with:
        - 'success': bool indicating if sync was successful
        - 'message': descriptive message about the result
        - 'path': path to the CSV file if successful, None otherwise
    """
    logging.info(f"=== SYNC GOOGLE SHEET TOOL CALLED ===")
    logging.info(f"URL: {google_sheets_url}")

    if not google_sheets_url or not google_sheets_url.strip():
        return {
            "success": False,
            "message": "No Google Sheets URL provided",
            "path": None
        }

    # Call the sync function
    result_path = sync_google_sheet_to_csv(google_sheets_url)

    if result_path:
        return {
            "success": True,
            "message": f"Successfully synced Google Sheet to {result_path}",
            "path": result_path
        }
    else:
        return {
            "success": False,
            "message": "Failed to sync Google Sheet. Please check that the sheet is public and has the required columns (company_id, company_name, industry, company_domain).",
            "path": None
        }
