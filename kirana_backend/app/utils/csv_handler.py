"""CSV file handling utilities for bulk imports."""

import csv
from io import StringIO
from typing import List, Dict, Any


def parse_csv_file(file_content: str) -> List[Dict[str, Any]]:
    """
    Parse CSV file content into list of dictionaries.
    
    Args:
        file_content: CSV file content as string
        
    Returns:
        List of dictionaries with row data
    """
    rows = []
    csv_reader = csv.DictReader(StringIO(file_content))
    
    if csv_reader.fieldnames is None:
        return rows
    
    for row in csv_reader:
        rows.append(row)
    
    return rows


def validate_reorder_csv(rows: List[Dict[str, Any]]) -> tuple[bool, str]:
    """
    Validate reorder CSV format.
    
    Args:
        rows: List of CSV rows
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    required_fields = {"product_id", "quantity"}
    
    if not rows:
        return False, "CSV file is empty"
    
    first_row = rows[0]
    if not all(field in first_row for field in required_fields):
        return False, f"Missing required columns. Expected: {required_fields}"
    
    for idx, row in enumerate(rows, start=1):
        try:
            int(row.get("product_id", ""))
            int(row.get("quantity", ""))
        except ValueError:
            return False, f"Row {idx}: product_id and quantity must be integers"
    
    return True, ""
