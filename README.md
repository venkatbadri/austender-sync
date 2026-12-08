# AusTender to Zoho Analytics Automated Sync

## What This Project Does
This project automatically extracts Australian Government contract notices from the official **AusTender Open Contracting Data Standard (OCDS) API**, flattens the data into a clean spreadsheet (`austender_data.csv`), and stores it in this private repository so **Zoho Analytics** can ingest it automatically.

## How It Works
1. **Automated Schedule (`.github/workflows/sync.yml`):** Every hour at 17 minutes past the hour, GitHub Actions spins up a cloud runner.
2. **Data Extraction (`fetch_austender.py`):** The Python script queries AusTender for contracts modified in the last 30 days, extracts key fields (Contract ID, Title, Value, Agency, Supplier Name, ABN, Dates), and removes any duplicate `CN_ID` records.
3. **CSV Storage (`austender_data.csv`):** The script overwrites `austender_data.csv` in this repository with the clean dataset.
4. **Zoho Analytics Sync:** Zoho Analytics fetches the raw CSV URL on an hourly schedule using a read-only GitHub Personal Access Token, updating existing rows and appending new ones based on `CN_ID`.

## Repository Structure
- `fetch_austender.py` — Main Python extraction and deduplication script.
- `.github/workflows/sync.yml` — GitHub Actions workflow configuration.
- `austender_data.csv` — Output CSV file generated automatically by the workflow.
- `README.md` — Project documentation.
