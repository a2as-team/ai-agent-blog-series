import csv
from typing import List, Dict

def get_companies_from_csv(csv_path: str = "companies.csv") -> List[Dict[str, str]]:
    """
    Reads the companies.csv file and returns a list of company dictionaries.
    Each dictionary contains keys: company_id, company_name, industry, company_domain.
    """
    companies = []
    with open(csv_path, newline='', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            companies.append({
                "company_id": row["company_id"],
                "company_name": row["company_name"],
                "industry": row["industry"],
                "company_domain": row["company_domain"]
            })
    return companies

if __name__ == "__main__":
    companies = get_companies_from_csv()
    for company in companies:
        print(company)
