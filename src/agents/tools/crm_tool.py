import csv
import os
from typing import List, Dict, Iterator, Optional

# NOTE: google client libraries are optional. Imports for those libraries are
# performed at runtime inside the GoogleSheetsIntegration methods so the module
# remains importable in environments where google-api-python-client is not
# installed. This keeps the dependency optional and avoids hard failures on
# import.


def get_companies_from_csv(csv_path: str = "../../data/companies.csv") -> List[Dict[str, str]]:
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
    with open(csv_path, newline="", encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            companies.append({
                "company_id": row.get("company_id", ""),
                "company_name": row.get("company_name", ""),
                "industry": row.get("industry", ""),
                "company_domain": row.get("company_domain", ""),
            })
    return companies


def get_companies_dict(csv_path: str = "../../data/companies.csv") -> Dict[str, Dict[str, str]]:
    """Read companies from a CSV into a dictionary keyed by company_id.

    Rows without a ``company_id`` are ignored. The returned mapping is useful
    when callers need O(1) access to a company by id rather than scanning a
    list.

    Args:
        csv_path: Path to the CSV file.

    Returns:
        A dictionary mapping ``company_id`` -> company-detail-dict. Each value
        is a dictionary with the keys ``company_name``, ``industry``, and
        ``company_domain``. Leading/trailing whitespace is stripped from
        string values.
    """
    companies: Dict[str, Dict[str, str]] = {}
    csv_path = os.fspath(csv_path)
    with open(csv_path, newline="", encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            company_id = (row.get("company_id") or "").strip()
            if not company_id:
                # skip rows without an id
                continue
            companies[company_id] = {
                "company_name": row.get("company_name", "").strip(),
                "industry": row.get("industry", "").strip(),
                "company_domain": row.get("company_domain", "").strip(),
            }
    return companies


def yield_companies(csv_path: str = "../../data/companies.csv") -> Iterator[Dict[str, str]]:
    """Yield company rows from a CSV one at a time.

    This generator yields dictionaries in the same shape as
    :func:`get_companies_from_csv` but reads and yields rows lazily. Use this
    when processing large CSVs to avoid loading the entire dataset into
    memory.

    Args:
        csv_path: Path to the CSV file.

    Yields:
        dict: A single company dictionary per iteration.
    """
    csv_path = os.fspath(csv_path)
    with open(csv_path, newline="", encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            yield {
                "company_id": row.get("company_id", ""),
                "company_name": row.get("company_name", ""),
                "industry": row.get("industry", ""),
                "company_domain": row.get("company_domain", ""),
            }


class GoogleSheetsIntegration:
    """Integration helper for Google Sheets.

    This class provides small convenience methods to read and write ranges that
    represent company rows. It performs the imports for google client libraries
    at runtime so the module can be imported without the optional dependency.

    Usage:
        sheets = GoogleSheetsIntegration(credentials_path='sa.json', spreadsheet_id='...')
        rows = sheets.read_companies('A2:D')

    The class intentionally keeps behavior simple: it reads/writes values using
    the Sheets `values` API and maps rows to dictionaries with the standard
    company keys.
    """

    def __init__(self, credentials_path: str, spreadsheet_id: str) -> None:
        self.credentials_path = credentials_path
        self.spreadsheet_id = spreadsheet_id
        self._service = None

    def _ensure_clients(self):
        """Lazy-import and initialize Google Sheets client libraries.

        This method will raise ImportError with a helpful message if the
        runtime environment does not have the required packages installed.
        """
        try:
            # Import here to keep the top-level module import cheap and optional
            from google.oauth2 import service_account as _service_account
            from googleapiclient.discovery import build as _build
        except ImportError as exc:  # pragma: no cover - environment-dependent
            raise ImportError(
                "Google Sheets client libraries are required for GoogleSheetsIntegration. "
                "Install with: pip install google-api-python-client google-auth-oauthlib"
            ) from exc

        if self._service is None:
            creds = _service_account.Credentials.from_service_account_file(
                self.credentials_path,
                scopes=["https://www.googleapis.com/auth/spreadsheets"],
            )
            self._service = _build("sheets", "v4", credentials=creds)
        return self._service

    def read_companies(self, range_name: str = "A2:D") -> List[Dict[str, str]]:
        """Read rows from the spreadsheet and return company dictionaries.

        Args:
            range_name: A1-range specifying where company rows are stored. The
                function expects columns in the order: company_id, company_name,
                industry, company_domain but will tolerate shorter rows.

        Returns:
            A list of company dictionaries.
        """
        service = self._ensure_clients()
        result = service.spreadsheets().values().get(spreadsheetId=self.spreadsheet_id, range=range_name).execute()
        values = result.get("values", [])
        companies: List[Dict[str, str]] = []
        for row in values:
            # normalize to length 4
            normalized = [str(c) if c is not None else "" for c in row]
            while len(normalized) < 4:
                normalized.append("")
            companies.append({
                "company_id": normalized[0],
                "company_name": normalized[1],
                "industry": normalized[2],
                "company_domain": normalized[3],
            })
        return companies

    def write_companies(self, companies: List[Dict[str, str]], range_name: str = "A2") -> None:
        """Write provided company dictionaries into the target sheet range.

        This method performs a single values.update call which overwrites the
        destination range. Callers who need append behavior should implement an
        append wrapper that calls the Sheets `append` API.

        Args:
            companies: The list of company data to write.
            range_name: The A1 notation of the top-left cell to start writing to.
                        Defaults to "A2".
        """
        service = self._ensure_clients()
        values = [[
            c.get("company_id", ""),
            c.get("company_name", ""),
            c.get("industry", ""),
            c.get("company_domain", ""),
        ] for c in companies]
        body = {"values": values}
        service.spreadsheets().values().update(
            spreadsheetId=self.spreadsheet_id,
            range=range_name,
            valueInputOption="RAW",
            body=body,
        ).execute()


class MCPIntegration:
    """Placeholder for MCP (Model Context Protocol) integration.

    Implement methods for syncing company data to/from an MCP store. This is
    intentionally a small stub so callers can import from this module even when
    real MCP client libs are not available.
    """

    def __init__(self, config: Optional[Dict] = None) -> None:
        """Create a lightweight MCP integration stub.

        The MCPIntegration class is a placeholder to show where Model Context
        Protocol syncing logic would be implemented. It accepts a configuration
        mapping which callers can use to pass authentication and endpoint
        information. Concrete implementations should extend this class and add
        real push/pull logic.

        Args:
            config: Optional mapping with configuration parameters required to
                initialise an MCP client (for example API keys, endpoints,
                workspace ids, etc.).
        """
        self.config = config or {}

    def push_company(self, company: Dict[str, str]) -> None:
        """Push a single company record to an MCP-backed store.

        This method is intentionally unimplemented in the generic repo. A
        concrete project should override this method with code that maps the
        company dictionary to the MCP model and performs the required API
calls.

        Args:
            company: Company record to push. Expected to contain the keys
                ``company_id``, ``company_name``, ``industry``, ``company_domain``.

        Raises:
            NotImplementedError: Always in this stub implementation.
        """
        raise NotImplementedError("MCP push integration is not implemented; extend MCPIntegration with concrete logic")

    def pull_companies(self) -> Iterator[Dict[str, str]]:
        """Yield companies from an MCP-backed store.

        Concrete implementations should query the MCP backend and yield company
        dictionaries matching the expected shape.

        Yields:
            dict: Company dictionaries.

        Raises:
            NotImplementedError: Always in this stub implementation.
        """
        raise NotImplementedError("MCP pull integration is not implemented; extend MCPIntegration with concrete logic")
        yield {} # Added to make this a valid generator


__all__ = [
    "get_companies_from_csv",
    "get_companies_dict",
    "yield_companies",
    "GoogleSheetsIntegration",
    "MCPIntegration",
]
