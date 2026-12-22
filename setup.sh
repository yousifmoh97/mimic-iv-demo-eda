#!/usr/bin/env bash
set -euo pipefail

mkdir -p data/raw data/processed
pip install -U physionet
physionet download mimic-iv-demo --version 2.2 --output data/raw
python3 src/check_mimic.py
