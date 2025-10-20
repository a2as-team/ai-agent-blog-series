import csv
import os
import re
import logging
from typing import List, Dict, Iterator, Optional, Any
from dotenv import load_dotenv
from pathlib import Path

# Get the agents directory (where .env is)
agents_dir = Path(__file__).parent.parent
root_dir = agents_dir.parent.parent  # Go up two levels to get to root directory

# Load environment variables from agents directory
load_dotenv(dotenv_path=agents_dir / ".env")

# CSV Functions
def get_companies_from_csv(csv_path: str = None) -> List[Dict[str, str]]:
    if csv_path is None:
        csv_path = root_dir / "data" / "companies.csv"
    """Read all companies from a CSV file and return a list of dictionaries.
    
    This function opens the CSV at ``csv_path`` and reads rows using
    :class:`csv.DictReader`. Each returned dictionary will contain the keys
    ``company_id``, ``company_name``, ``industry``, and ``company_domain``.
    The function is defensive: missing columns are filled with the empty
    string rather than raising an error. This permits working with slightly
    malformed inputs while preserving the row count.
    
    Args:
        csv_path: Path to the CSV file. Can be a string or any object
            accepted by :func:`os.fspath`.
    
    Returns:
        A list of dictionaries, one per row in the CSV. Each dictionary has
        the shape ``{"company_id": str, "company_name": str, "industry": str, "company_domain": str}``.
    
    Example:
        >>> companies = get_companies_from_csv("data/companies.csv")
        >>> isinstance(companies, list)
        True
    """
    companies: List[Dict[str, str]] = []
    csv_path = os.fspath(csv_path)
    
    try:
        with open(csv_path, newline="", encoding="utf-8") as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                companies.append({
                    "company_id": row.get("company_id", ""),
                    "company_name": row.get("company_name", ""),
                    "industry": row.get("industry", ""),
                    "company_domain": row.get("company_domain", ""),
                })
    except FileNotFoundError:
        print(f"Warning: CSV file not found at {csv_path}")
        return []
    
    return companies




# Google Sheets Functions
def extract_spreadsheet_id(url_or_id: str) -> tuple[Optional[str], Optional[str]]:
    """Extract spreadsheet ID and gid (sheet/tab ID) from a Google Sheets URL.

    Args:
        url_or_id: Either a full Google Sheets URL or just the spreadsheet ID

    Returns:
        A tuple of (spreadsheet_id, gid) where gid is the specific sheet/tab ID or None

    Example:
        >>> extract_spreadsheet_id("https://docs.google.com/spreadsheets/d/1abc123/edit")
        ('1abc123', None)
        >>> extract_spreadsheet_id("https://docs.google.com/spreadsheets/d/1abc123/edit?gid=123")
        ('1abc123', '123')
        >>> extract_spreadsheet_id("1abc123")
        ('1abc123', None)
    """
    if not url_or_id:
        return None, None

    # If it looks like a URL, extract the ID and gid
    if "docs.google.com" in url_or_id:
        # Match pattern: /d/{SPREADSHEET_ID}/
        match = re.search(r'/d/([a-zA-Z0-9-_]+)', url_or_id)
        if not match:
            return None, None

        spreadsheet_id = match.group(1)

        # Extract gid parameter if present
        gid_match = re.search(r'[?&#]gid=([0-9]+)', url_or_id)
        gid = gid_match.group(1) if gid_match else None

        return spreadsheet_id, gid

    # Otherwise assume it's already an ID (no gid)
    return url_or_id.strip(), None


def read_companies_from_public_sheet(spreadsheet_id: str,
                                     range_name: str = "A2:D",
                                     gid: Optional[str] = None) -> List[Dict[str, str]]:
    """Read company data from a PUBLIC Google Sheet (no authentication needed).

    This method works without any authentication if the sheet is set to
    "Anyone with the link can view". It's the most reliable method when you
    don't need write access.

    Args:
        spreadsheet_id: The ID of the Google Sheet to read from.
        range_name: Not used for public export, but kept for API compatibility.
        gid: Optional sheet/tab ID (gid parameter from URL) to export a specific tab.

    Returns:
        A list of company dictionaries with keys: company_id, company_name,
        industry, company_domain.
    """
    try:
        import requests
    except ImportError:
        print("✗ requests library required for public sheet access")
        print("  Install with: pip install requests")
        import logging
        logging.error("requests library not installed - cannot read from Google Sheets")
        return []

    # Google Sheets public CSV export URL
    # If gid is provided, include it to export a specific tab/sheet
    if gid:
        url = f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/export?format=csv&gid={gid}"
    else:
        url = f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/export?format=csv"

    try:
        print(f"→ Attempting to read from public sheet (no auth) {spreadsheet_id}")
        import logging
        logging.info(f"Fetching Google Sheet as CSV: {url}")

        response = requests.get(url, timeout=10)
        response.raise_for_status()

        # Log the first 200 characters of the response for debugging
        logging.info(f"Response status: {response.status_code}")
        logging.info(f"Response preview: {response.text[:200]}")

        # Parse CSV
        from io import StringIO

        csv_content = StringIO(response.text)
        reader = csv.DictReader(csv_content)
        companies = []

        # Check if required columns exist
        fieldnames = reader.fieldnames
        logging.info(f"CSV headers found: {fieldnames}")

        required_fields = ["company_id", "company_name", "industry", "company_domain"]
        missing_fields = [field for field in required_fields if field not in (fieldnames or [])]

        if missing_fields:
            logging.error(f"Missing required columns in Google Sheet: {missing_fields}")
            logging.error(f"Found columns: {fieldnames}")
            logging.error(f"Expected columns: {required_fields}")
            print(f"✗ Missing columns: {missing_fields}")
            print(f"  Found: {fieldnames}")
            print(f"  Expected: {required_fields}")
            return []

        for row_num, row in enumerate(reader, start=2):  # Start at 2 because row 1 is header
            companies.append({
                "company_id": row.get("company_id", ""),
                "company_name": row.get("company_name", ""),
                "industry": row.get("industry", ""),
                "company_domain": row.get("company_domain", ""),
            })

        logging.info(f"Successfully parsed {len(companies)} companies from Google Sheet")
        print(f"✓ Successfully read {len(companies)} companies from public sheet")
        return companies

    except requests.exceptions.HTTPError as e:
        error_msg = f"HTTP Error reading from public sheet: {e}"
        print(f"✗ {error_msg}")
        print(f"  Status code: {response.status_code if 'response' in locals() else 'N/A'}")
        print(f"  Make sure the sheet is set to 'Anyone with the link can view'")
        print(f"  Go to: Share → Change to 'Anyone with the link' → Viewer")
        import logging
        logging.error(error_msg)
        logging.error("Check sheet permissions: https://support.google.com/docs/answer/2494822")
        return []
    except Exception as e:
        error_msg = f"Error reading from public sheet: {e}"
        print(f"✗ {error_msg}")
        print(f"  Make sure the sheet is set to 'Anyone with the link can view'")
        import logging
        logging.error(error_msg)
        import traceback
        logging.error(traceback.format_exc())
        return []


def get_sheets_service(api_key: Optional[str] = None, 
                      credentials_path: Optional[str] = None,
                      require_write: bool = False):
    """Create and return a Google Sheets service object.
    
    IMPORTANT: API keys only work for READ operations. For WRITE operations
    (update, append), you MUST use service account or OAuth2 credentials.
    
    Args:
        api_key: Google API key for authentication (READ-ONLY access).
                If None, will try to get from SHEETS_API_KEY env var.
        credentials_path: Path to service account JSON file for authentication
                         (READ/WRITE access). If None, will try SERVICE_ACCOUNT_FILE env var.
        require_write: If True, will not allow API key authentication.
    
    Returns:
        A Google Sheets service object.
    
    Raises:
        ImportError: If required Google libraries are not installed.
        ValueError: If authentication method is insufficient for requested operation.
    """
    try:
        from googleapiclient.discovery import build
    except ImportError as exc:
        raise ImportError(
            "Google Sheets client libraries are required. "
            "Install with: pip install google-api-python-client google-auth google-auth-oauthlib"
        ) from exc
    
    # Check for service account first (supports both read and write)
    credentials_path = credentials_path or os.getenv("SERVICE_ACCOUNT_FILE")
    if credentials_path:
        try:
            from google.oauth2 import service_account
        except ImportError as exc:
            raise ImportError(
                "google-auth is required for service account authentication. "
                "Install with: pip install google-auth"
            ) from exc
        
        print(f"✓ Using service account credentials from: {credentials_path}")
        creds = service_account.Credentials.from_service_account_file(
            credentials_path,
            scopes=["https://www.googleapis.com/auth/spreadsheets"],
        )
        return build("sheets", "v4", credentials=creds)
    
    # API key only works for read operations
    if not require_write:
        api_key = api_key or os.getenv("SHEETS_API_KEY")
        if api_key:
            print(f"✓ Using API key authentication (read-only)")
            print(f"  API Key: {api_key[:10]}..." if len(api_key) > 10 else f"  API Key: {api_key}")
            
            # CRITICAL: Temporarily disable gcloud default credentials
            # This prevents gcloud CLI credentials from interfering with API key
            old_app_creds = os.environ.get('GOOGLE_APPLICATION_CREDENTIALS')
            if 'GOOGLE_APPLICATION_CREDENTIALS' in os.environ:
                del os.environ['GOOGLE_APPLICATION_CREDENTIALS']
            
            try:
                # Build without credentials - API key only
                service = build('sheets', 'v4', developerKey=api_key, cache_discovery=False)
                return service
            finally:
                # Restore the old value if it existed
                if old_app_creds:
                    os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = old_app_creds
    
    if require_write:
        raise ValueError(
            "Write operations require service account credentials. "
            "API keys only support read operations. "
            "Please provide a service account credentials file path or "
            "set SERVICE_ACCOUNT_FILE environment variable."
        )
    
    raise ValueError(
        "No authentication method provided. Please provide either an API key "
        "(for read-only) or service account credentials path, "
        "or set SHEETS_API_KEY or SERVICE_ACCOUNT_FILE environment variables."
    )


def read_companies_from_sheet(spreadsheet_id: str,
                             range_name: str = "A2:D",
                             api_key: Optional[str] = None,
                             credentials_path: Optional[str] = None,
                             try_public: bool = True,
                             gid: Optional[str] = None) -> List[Dict[str, str]]:
    """Read company data from a Google Sheet using multiple methods.

    This function tries multiple authentication methods in order:
    1. Service account credentials (if provided)
    2. API key (if provided)
    3. Public sheet access (no auth, if try_public=True)

    Args:
        spreadsheet_id: The ID of the Google Sheet to read from.
        range_name: A1-range specifying where company rows are stored. The
            function expects columns in the order: company_id, company_name,
            industry, company_domain but will tolerate shorter rows.
        api_key: Optional API key for authentication.
        credentials_path: Optional path to service account credentials.
        try_public: If True, will attempt to read as public sheet if other methods fail.
        gid: Optional sheet/tab ID for multi-sheet documents.

    Returns:
        A list of company dictionaries with keys: company_id, company_name,
        industry, company_domain.
    """
    # Method 1: Try with credentials/API key
    try:
        service = get_sheets_service(api_key, credentials_path)
        
        print(f"→ Attempting to read from spreadsheet {spreadsheet_id}, range {range_name}")
        result = service.spreadsheets().values().get(
            spreadsheetId=spreadsheet_id, 
            range=range_name
        ).execute()
        
        values = result.get("values", [])
        companies: List[Dict[str, str]] = []
        
        for row in values:
            # Normalize to length 4
            normalized = [str(c) if c is not None else "" for c in row]
            while len(normalized) < 4:
                normalized.append("")
            
            companies.append({
                "company_id": normalized[0],
                "company_name": normalized[1],
                "industry": normalized[2],
                "company_domain": normalized[3],
            })
        
        print(f"✓ Successfully read {len(companies)} companies from Google Sheets (authenticated)")
        return companies
    
    except Exception as e:
        print(f"✗ Authenticated read failed: {e}")
        
        # Method 2: Try public sheet access
        if try_public:
            print("\n→ Attempting public sheet access (no authentication)...")
            companies = read_companies_from_public_sheet(spreadsheet_id, range_name, gid=gid)
            if companies:
                return companies
        
        print(f"\n✗ All methods failed to read from Google Sheet")
        import traceback
        traceback.print_exc()
        return []


def get_companies_from_source(
    google_sheets_url: Optional[str] = None,
    csv_path: Optional[str] = None,
    spreadsheet_range: str = "A2:D",
    api_key: Optional[str] = None,
    credentials_path: Optional[str] = None,
    try_public: bool = True
) -> List[Dict[str, str]]:
    """Get companies from either Google Sheets or CSV file, with fallback logic.
    
    This is a convenience function that handles the logic of choosing between
    Google Sheets and CSV based on what's provided. It tries multiple Google
    Sheets access methods before falling back to CSV.
    
    Priority:
    1. If google_sheets_url is provided and valid, try Google Sheets with:
       a. Service account credentials (if available)
       b. API key (if available)
       c. Public sheet access (no auth)
    2. Fall back to CSV file
    
    Args:
        google_sheets_url: Optional Google Sheets URL or spreadsheet ID
        csv_path: Optional path to CSV file. If None, uses default location.
        spreadsheet_range: Range to read from Google Sheets (default: "A2:D")
        api_key: Optional API key for Google Sheets authentication
        credentials_path: Optional path to service account credentials
        try_public: If True, will attempt public sheet access as fallback
    
    Returns:
        List of company dictionaries, or empty list if both sources fail
    """
    # Auto-discover credentials if not provided
    if not api_key and not credentials_path:
        # First try to find service account
        credentials_path = setup_service_account_auth()
        # If no service account, try API key
        if not credentials_path:
            api_key = os.getenv("SHEETS_API_KEY")
            if api_key:
                print(f"✓ Found SHEETS_API_KEY environment variable")
    
    # Try Google Sheets first if URL is provided
    if google_sheets_url:
        spreadsheet_id, gid = extract_spreadsheet_id(google_sheets_url)
        if spreadsheet_id:
            print(f"\n{'='*60}")
            print(f"Attempting to read from Google Sheets")
            print(f"Spreadsheet ID: {spreadsheet_id}")
            if gid:
                print(f"Sheet/Tab GID: {gid}")
            print(f"Range: {spreadsheet_range}")
            print(f"{'='*60}\n")

            companies = read_companies_from_sheet(
                spreadsheet_id=spreadsheet_id,
                range_name=spreadsheet_range,
                api_key=api_key,
                credentials_path=credentials_path,
                try_public=try_public,
                gid=gid
            )
            if companies:
                print(f"\n{'='*60}")
                print(f"✓ Successfully loaded {len(companies)} companies from Google Sheets")
                print(f"{'='*60}\n")
                return companies
            else:
                print("\n✗ Failed to load from Google Sheets, falling back to CSV\n")
        else:
            print(f"\n✗ Invalid Google Sheets URL provided: {google_sheets_url}")
            print("Falling back to CSV\n")
    
    # Fall back to CSV
    if csv_path is None:
        csv_path = root_dir / "data" / "companies.csv"
    
    print(f"\n{'='*60}")
    print(f"Reading from CSV file: {csv_path}")
    print(f"{'='*60}\n")
    
    companies = get_companies_from_csv(csv_path)
    if companies:
        print(f"\n✓ Successfully loaded {len(companies)} companies from CSV\n")
    else:
        print(f"\n✗ Failed to load companies from CSV at {csv_path}\n")
    
    return companies



def setup_service_account_auth() -> Optional[str]:
    """Helper function to set up service account authentication.
    
    This function checks for service account credentials in common locations:
    1. SERVICE_ACCOUNT_FILE environment variable
    2. 'service_account.json' in current directory
    3. 'credentials/service_account.json'
    
    To create service account credentials:
    1. Go to Google Cloud Console (https://console.cloud.google.com)
    2. Create or select a project
    3. Enable Google Sheets API
    4. Create a service account (IAM & Admin > Service Accounts)
    5. Download JSON key file
    6. Share your Google Sheet with the service account email
    
    Returns:
        Path to service account file if found, None otherwise.
    """
    # Check environment variable
    if os.getenv("SERVICE_ACCOUNT_FILE"):
        # Try relative to agents directory first
        path = os.path.join(agents_dir, os.getenv("SERVICE_ACCOUNT_FILE"))
        if os.path.exists(path):
            return path
        # Try absolute path
        abs_path = os.getenv("SERVICE_ACCOUNT_FILE")
        if os.path.exists(abs_path):
            return abs_path
    
    # Check common locations
    common_paths = [
        os.path.join(agents_dir, "spreadsheet-example-240602-fec85a55a3e8.json"),
        "service_account.json",
        "credentials/service_account.json",
        "../credentials/service_account.json",
        "../../credentials/service_account.json",
    ]
    
    for path in common_paths:
        if os.path.exists(path):
            print(f"Found service account credentials at: {path}")
            return path
    
    # No service account found
    return None

def sync_google_sheet_to_csv(
    google_sheets_url: str,
    output_filename: Optional[str] = None
) -> Optional[str]:
    """
    Sync companies from Google Sheets to a local CSV file.

    This function fetches company data from a Google Sheets URL and saves it
    to a CSV file in the data directory. By default, it overwrites companies.csv.

    Args:
        google_sheets_url: The Google Sheets URL to sync from
        output_filename: Optional name of the output CSV file. If None, defaults to "companies.csv"

    Returns:
        Absolute path to the created CSV file if successful, None otherwise

    Example:
        >>> path = sync_google_sheet_to_csv("https://docs.google.com/spreadsheets/d/...")
        >>> print(f"Synced to: {path}")
    """
    import logging

    # Use default filename if not provided
    if output_filename is None:
        output_filename = "companies.csv"

    print(f"\n{'='*60}")
    print(f"Syncing Google Sheets to Local CSV")
    print(f"{'='*60}")
    print(f"Google Sheets URL: {google_sheets_url}")
    print(f"Output filename: {output_filename}")

    # Fetch companies from Google Sheets
    logging.info(f"Fetching companies from Google Sheets: {google_sheets_url}")
    companies = get_companies_from_source(google_sheets_url=google_sheets_url)

    if not companies:
        logging.error("Failed to load companies from Google Sheets")
        print(f"✗ Failed to sync - no companies loaded")
        print(f"  Check that:")
        print(f"    1. Sheet is set to 'Anyone with the link can view'")
        print(f"    2. Sheet has columns: company_id, company_name, industry, company_domain")
        return None

    # Determine output path
    output_path = root_dir / "data" / output_filename
    output_path.parent.mkdir(exist_ok=True)

    # Save to CSV
    try:
        with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['company_id', 'company_name', 'industry', 'company_domain']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

            writer.writeheader()
            for company in companies:
                writer.writerow(company)

        abs_path = str(output_path.absolute())
        logging.info(f"Successfully synced {len(companies)} companies to {abs_path}")
        print(f"✓ Synced {len(companies)} companies to: {output_filename}")
        print(f"{'='*60}\n")
        return abs_path

    except Exception as e:
        logging.error(f"Failed to write CSV file: {e}")
        print(f"✗ Failed to save CSV: {e}")
        return None

__all__ = [
    # CSV functions
    "get_companies_from_csv",
    # Google Sheets functions
    "extract_spreadsheet_id",
    "get_sheets_service",
    "read_companies_from_sheet",
    "read_companies_from_public_sheet",
    "get_companies_from_source",
    "sync_google_sheet_to_csv",
    "setup_service_account_auth",
]

