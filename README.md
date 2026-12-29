# MIMIC-IV Clinical Database Demo EDA

A clean, reproducible starter project for learning clinical electronic health record (EHR) data pipelines and exploratory data analysis in Python using the **MIMIC-IV Clinical Database Demo v2.2**.

## Project Goal

Build reliable, well-structured clinical data workflows from the ground up:

1. **Standard library first** — parse compressed EHR tables directly with `csv`, `gzip`, and `pathlib` to understand raw schemas and verify data integrity.
2. **Vectorized analysis next** — expand into NumPy and Pandas for cohort summaries, data quality checks, and exploratory visualization inside notebooks and reusable modules.

## Folder Structure

```text
mimic-iv-demo-eda/
├── data/                # Local only — excluded from Git (.gitignore)
│   ├── raw/             # Downloaded MIMIC-IV Demo v2.2 files
│   └── processed/       # Derived tables and intermediate outputs
├── notebooks/           # Exploratory Jupyter notebooks (.gitkeep tracked)
├── src/
│   └── check_mimic.py   # Standard-library check for patients.csv.gz
├── .gitignore           # Blocks clinical datasets, data/, and Python clutter
├── LICENSE              # MIT License
├── README.md
└── setup.sh             # Downloads dataset and runs integrity verification
```

> **Data governance note:** All clinical data files (`*.csv`, `*.csv.gz`, `*.zip`, `*.nii`, `*.nii.gz`, `*.dcm`) and the entire `data/` directory are gitignored so patient-level data is never committed to version control.

## Reproducing Locally

Run the setup script from the repository root (Python 3.10+ recommended; using a virtual environment such as `.venv/` is encouraged):

```bash
./setup.sh
```

This script:

1. Creates `data/raw/` and `data/processed/`.
2. Installs/upgrades the [`physionet`](https://pypi.org/project/physionet/) CLI package.
3. Downloads `mimic-iv-demo` v2.2 into `data/raw/`.
4. Runs `python3 src/check_mimic.py` to locate `patients.csv.gz`, inspect its headers and first 3 rows, and verify the expected 100 patient rows.

Then run `python3 src/cohort_summary.py` to print patient-level, admission-level, and joined cohort summary statistics using only the Python standard library.

## Dataset Citation

If you use or build on this repository, please cite the original dataset:

> Johnson, A., Bulgarelli, L., Pollard, T., Horng, S., Celi, L. A., and Mark, R. (2023). 'MIMIC-IV Clinical Database Demo' (version 2.2), PhysioNet. https://doi.org/10.13026/dp1f-ex47

## License

Code in this repository is licensed under the [MIT License](LICENSE). The MIMIC-IV Clinical Database Demo dataset is governed by its own PhysioNet license terms.