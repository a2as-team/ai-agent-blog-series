import csv
from typing import List, Dict


def get_companies_from_csv(
    csv_path: str = "../../data/companies.csv",
) -> List[Dict[str, str]]:
    """
    Reads a CSV file containing company data and returns a list of dictionaries.
    Each dictionary contains the following keys:
        - company_id
        - company_name
        - industry
        - company_domain
    The CSV file must have columns matching these keys.
    """
    companies = []
    with open(csv_path, newline="", encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            companies.append(
                {
                    "company_id": row["company_id"],
                    "company_name": row["company_name"],
                    "industry": row["industry"],
                    "company_domain": row["company_domain"],
                }
            )
    return companies


if __name__ == "__main__":
    companies = get_companies_from_csv()
    for company in companies:
        print(company)
