# app/shared/utils/csv_utils.py
# Generic CSV utility functions for logging events (used by both crypto and equity)

import os
import csv


def append_dict_to_csv(csv_file: str, row: dict):
    """
    Appends a dictionary as a row to a CSV file.
    Creates directories and headers if they don't exist.
    """
    if not row:
        return  # Safety check in case empty dict passed

    os.makedirs(os.path.dirname(csv_file), exist_ok=True)
    file_exists = os.path.isfile(csv_file)

    with open(csv_file, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=row.keys())
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)
