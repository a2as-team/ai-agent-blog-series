import unittest
from pathlib import Path
import os
import tempfile
import csv
"""Unit tests for the CRM tool module."""

import unittest
from pathlib import Path
import os
import tempfile
import csv
import sys

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.agents.tools.crm_tool import get_companies_from_csv

class TestCRMTool(unittest.TestCase):
    """Test cases for CRM tool functions."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.test_data = [
            {"company_id": "1", "company_name": "Test Corp", "industry": "Testing", "company_domain": "test.com"},
            {"company_id": "2", "company_name": "Dev Inc", "industry": "Development", "company_domain": "dev.com"},
        ]
        
        # Create temporary CSV file
        self.temp_dir = tempfile.mkdtemp()
        self.csv_path = Path(self.temp_dir) / "test_companies.csv"
        
        with open(self.csv_path, 'w', newline='') as csvfile:
            fieldnames = ["company_id", "company_name", "industry", "company_domain"]
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(self.test_data)

    def tearDown(self):
        """Clean up after tests."""
        if self.csv_path.exists():
            self.csv_path.unlink()
        os.rmdir(self.temp_dir)

    def test_csv_file_exists(self):
        """Simple test to verify test file creation."""
        self.assertTrue(self.csv_path.exists())
        self.assertTrue(self.csv_path.is_file())

    def test_get_companies_from_csv(self):
        """Test reading companies from CSV file."""
        companies = get_companies_from_csv(self.csv_path)
        self.assertEqual(len(companies), 2)
        self.assertEqual(companies[0]["company_name"], "Test Corp")
        self.assertEqual(companies[1]["company_domain"], "dev.com")

if __name__ == '__main__':
    unittest.main()