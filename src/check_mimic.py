"""Verify the downloaded MIMIC-IV Clinical Database Demo v2.2 patients table."""

import csv
import gzip
from pathlib import Path

EXPECTED_ROW_COUNT = 100


def main() -> None:
    matches = sorted(Path("data/raw").rglob("patients.csv.gz"))
    if not matches:
        raise SystemExit(
            "Error: could not find 'patients.csv.gz' under 'data/raw/'. "
            "Run './setup.sh' to download the dataset first."
        )

    patients_path = matches[0]
    print(f"Found file: {patients_path}")

    with gzip.open(patients_path, mode="rt", encoding="utf-8", newline="") as fh:
        reader = csv.reader(fh)
        headers = next(reader, None)
        if headers is None:
            raise SystemExit(f"Error: '{patients_path}' is empty.")

        first_rows: list[list[str]] = []
        row_count = 0
        for row in reader:
            row_count += 1
            if len(first_rows) < 3:
                first_rows.append(row)

    print(f"Columns ({len(headers)}): {headers}")
    print(f"Total rows: {row_count} (expected {EXPECTED_ROW_COUNT})")

    if row_count != EXPECTED_ROW_COUNT:
        raise SystemExit(
            f"Verification failed: expected {EXPECTED_ROW_COUNT} rows, got {row_count}."
        )

    print("Row count check: PASSED")
    print("First 3 rows:")
    for idx, row in enumerate(first_rows, start=1):
        print(f"  {idx}: {row}")


if __name__ == "__main__":
    main()
