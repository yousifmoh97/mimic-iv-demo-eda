"""Standard-library cohort summary for MIMIC-IV Clinical Database Demo v2.2."""

from collections import Counter, defaultdict
import csv
import gzip
from pathlib import Path

RAW_DIR = Path("data/raw")
REQUIRED_PATIENT_COLUMNS = {"subject_id", "gender", "anchor_age", "dod"}
REQUIRED_ADMISSION_COLUMNS = {
    "subject_id",
    "hadm_id",
    "admission_type",
    "discharge_location",
    "hospital_expire_flag",
}
MISSING_LABEL = "(missing)"


def find_raw_file(filename: str) -> Path:
    """Locate a dataset file anywhere under data/raw/."""
    matches = sorted(RAW_DIR.rglob(filename))
    if not matches:
        raise SystemExit(
            f"Error: could not find '{filename}' under '{RAW_DIR}/'. "
            "Run './setup.sh' to download the dataset first."
        )
    return matches[0]


def validate_headers(
    path: Path, fieldnames: list[str] | None, required: set[str]
) -> list[str]:
    """Verify the CSV has a header row containing all required columns."""
    if not fieldnames:
        raise SystemExit(f"Error: '{path}' is missing a header row.")
    missing = sorted(required - set(fieldnames))
    if missing:
        raise SystemExit(
            f"Error: '{path}' is missing required column(s): {missing}. "
            f"Found headers: {fieldnames}"
        )
    return fieldnames


def clean_category(value: str | None) -> str:
    """Normalize blank categorical values to an explicit missing label."""
    stripped = (value or "").strip()
    return stripped if stripped else MISSING_LABEL


def print_counter(title: str, counts: Counter[str], total: int) -> None:
    """Print category counts sorted descending by frequency, then label."""
    print(f"  {title}:")
    for label, count in sorted(counts.items(), key=lambda item: (-item[1], item[0])):
        pct = (count / total * 100) if total else 0.0
        print(f"    - {label}: {count} ({pct:.1f}%)")


def load_patients(
    path: Path,
) -> tuple[list[str], dict[str, tuple[str, int]], Counter[str], int]:
    """Load patient-level attributes into a subject_id -> (gender, anchor_age) map."""
    patients: dict[str, tuple[str, int]] = {}
    gender_counts: Counter[str] = Counter()
    dod_count = 0

    with gzip.open(path, mode="rt", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        headers = validate_headers(path, reader.fieldnames, REQUIRED_PATIENT_COLUMNS)

        for line_num, row in enumerate(reader, start=2):
            subject_id = (row["subject_id"] or "").strip()
            if not subject_id:
                raise SystemExit(
                    f"Error: blank subject_id at line {line_num} in '{path}'."
                )
            if subject_id in patients:
                raise SystemExit(
                    f"Error: duplicate subject_id '{subject_id}' at line {line_num} "
                    f"in '{path}'."
                )

            gender = clean_category(row["gender"])
            age_raw = (row["anchor_age"] or "").strip()
            if not age_raw:
                raise SystemExit(
                    f"Error: blank anchor_age for subject_id '{subject_id}' "
                    f"at line {line_num} in '{path}'."
                )
            anchor_age = int(age_raw)

            patients[subject_id] = (gender, anchor_age)
            gender_counts[gender] += 1
            if (row["dod"] or "").strip():
                dod_count += 1

    return headers, patients, gender_counts, dod_count


def summarize_admissions(
    path: Path,
    patients: dict[str, tuple[str, int]],
) -> tuple[
    list[str],
    set[str],
    Counter[str],
    Counter[str],
    Counter[str],
    Counter[str],
    dict[str, list[int]],
    set[str],
]:
    """Aggregate admission-level summaries and join patient anchor_age by subject_id."""
    hadm_ids: set[str] = set()
    admissions_per_subject: Counter[str] = Counter()
    admission_types: Counter[str] = Counter()
    discharge_locations: Counter[str] = Counter()
    expire_flags: Counter[str] = Counter()
    ages_by_expire: dict[str, list[int]] = defaultdict(list)
    unmatched_subjects: set[str] = set()

    with gzip.open(path, mode="rt", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        headers = validate_headers(path, reader.fieldnames, REQUIRED_ADMISSION_COLUMNS)

        for line_num, row in enumerate(reader, start=2):
            subject_id = (row["subject_id"] or "").strip()
            hadm_id = (row["hadm_id"] or "").strip()
            if not subject_id or not hadm_id:
                raise SystemExit(
                    f"Error: blank subject_id or hadm_id at line {line_num} in '{path}'."
                )
            if hadm_id in hadm_ids:
                raise SystemExit(
                    f"Error: duplicate hadm_id '{hadm_id}' at line {line_num} "
                    f"in '{path}'."
                )

            hadm_ids.add(hadm_id)
            admissions_per_subject[subject_id] += 1
            admission_types[clean_category(row["admission_type"])] += 1
            discharge_locations[clean_category(row["discharge_location"])] += 1

            expire_flag = clean_category(row["hospital_expire_flag"])
            expire_flags[expire_flag] += 1

            # IMPORTANT CAVEATS FOR THE JOIN BELOW:
            # 1. anchor_age is fixed at each patient's de-identified anchor_year,
            #    NOT dynamically adjusted to each admission's admittime. A patient
            #    admitted across multiple years appears with the same anchor_age
            #    on every admission (and MIMIC-IV caps ages >89 at 91).
            # 2. Patient-level vs. admission-level denominators differ: joining
            #    patients onto admissions weights each patient by their number of
            #    admissions, so the means below are admission-level averages
            #    rather than unique-patient averages.
            patient_info = patients.get(subject_id)
            if patient_info is None:
                unmatched_subjects.add(subject_id)
            elif expire_flag in ("0", "1"):
                _, anchor_age = patient_info
                ages_by_expire[expire_flag].append(anchor_age)

    return (
        headers,
        hadm_ids,
        admissions_per_subject,
        admission_types,
        discharge_locations,
        expire_flags,
        ages_by_expire,
        unmatched_subjects,
    )


def main() -> None:
    patients_path = find_raw_file("patients.csv.gz")
    admissions_path = find_raw_file("admissions.csv.gz")

    patient_headers, patients, gender_counts, dod_count = load_patients(patients_path)
    (
        admission_headers,
        hadm_ids,
        admissions_per_subject,
        admission_types,
        discharge_locations,
        expire_flags,
        ages_by_expire,
        unmatched_subjects,
    ) = summarize_admissions(admissions_path, patients)

    # Patient-level summary (denominator: unique subject_id in patients.csv.gz)
    total_patients = len(patients)
    ages = [anchor_age for _, anchor_age in patients.values()]
    min_age = min(ages)
    max_age = max(ages)
    mean_age = sum(ages) / total_patients

    print("=== Patients Summary (patient-level) ===")
    print(f"File: {patients_path}")
    print(f"Headers ({len(patient_headers)}): {patient_headers}")
    print(f"Total unique patients (subject_id): {total_patients}")
    print_counter("Gender split", gender_counts, total_patients)
    print(
        f"  anchor_age: min={min_age}, mean={mean_age:.2f}, max={max_age}"
    )
    dod_pct = (dod_count / total_patients * 100) if total_patients else 0.0
    print(f"  Patients with non-empty dod: {dod_count} ({dod_pct:.1f}%)")
    print()

    # Admission-level summary (denominator: unique hadm_id in admissions.csv.gz)
    total_admissions = len(hadm_ids)
    counts_per_patient = list(admissions_per_subject.values())
    patients_with_admissions = len(admissions_per_subject)
    patients_without_admissions = len(set(patients) - set(admissions_per_subject))
    multi_admit_patients = sum(1 for count in counts_per_patient if count > 1)
    in_hospital_deaths = expire_flags["1"]
    death_pct = (in_hospital_deaths / total_admissions * 100) if total_admissions else 0.0

    print("=== Admissions Summary (admission-level) ===")
    print(f"File: {admissions_path}")
    print(f"Headers ({len(admission_headers)}): {admission_headers}")
    print(f"Total unique admissions (hadm_id): {total_admissions}")
    print(
        "  Admissions per subject_id "
        f"(over {patients_with_admissions} patients with >=1 admission): "
        f"min={min(counts_per_patient)}, "
        f"mean={sum(counts_per_patient) / patients_with_admissions:.2f}, "
        f"max={max(counts_per_patient)}, "
        f"patients with >1 admission={multi_admit_patients}"
    )
    if patients_without_admissions:
        print(
            f"  Patients in patients.csv.gz with 0 admissions: "
            f"{patients_without_admissions}"
        )
    print_counter("Admission type", admission_types, total_admissions)
    print_counter("Discharge location", discharge_locations, total_admissions)
    print(
        f"  In-hospital deaths (hospital_expire_flag == '1'): "
        f"{in_hospital_deaths} / {total_admissions} ({death_pct:.2f}%)"
    )
    other_flags = {
        flag: count for flag, count in expire_flags.items() if flag not in ("0", "1")
    }
    if other_flags:
        print(f"  Unexpected hospital_expire_flag values: {other_flags}")
    print()

    # Joined summary (admission-level denominator; anchor_age is fixed at anchor_year)
    print("=== Joined Summary: anchor_age by In-Hospital Mortality (admission-level) ===")
    print(f"  Unmatched admission subject_ids: {len(unmatched_subjects)}")
    for flag, label in (
        ("1", "In-hospital death (hospital_expire_flag == '1')"),
        ("0", "Survived to discharge (hospital_expire_flag == '0')"),
    ):
        group_ages = ages_by_expire[flag]
        if group_ages:
            group_mean = sum(group_ages) / len(group_ages)
            print(
                f"  {label}: n={len(group_ages)} admissions, "
                f"mean anchor_age={group_mean:.2f}"
            )
        else:
            print(f"  {label}: n=0 admissions")
    print(
        "  Note: anchor_age is fixed at anchor_year (not adjusted to admittime), "
        "and patients with multiple admissions are counted once per admission."
    )


if __name__ == "__main__":
    main()
