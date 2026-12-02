# Data Quality Suite

English | [Français](README.fr.md)

**Data Quality Suite** brings eight standalone data quality tools together into a single Streamlit application with a shared workspace. You can profile a CSV, clean it, generate a YAML data contract, produce synthetic datasets, validate joins, compare file versions, assess re-identification risk, and redact PII in one local session.

The interface is fully bilingual (French and English) and switches languages at any time from the sidebar.

![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat&logo=python&logoColor=white)
![Streamlit 1.44+](https://img.shields.io/badge/Streamlit-1.44%2B-FF4B4B?style=flat&logo=streamlit&logoColor=white)
![pandas 2.2+](https://img.shields.io/badge/pandas-2.2%2B-150458?style=flat&logo=pandas&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-green?style=flat)
[![Version](https://img.shields.io/github/v/release/maxin-dac/data-quality-suite?display_name=tag)](https://github.com/maxin-dac/data-quality-suite/releases/latest)

![Data Quality Suite overview](screenshots/overview.png)

## Included tools

Each module in the suite is also maintained as a standalone repository. Follow the links below if you want to install, inspect, or contribute to a specific tool on its own:

| Phase | Tool | What it does | Repository |
| --- | --- | --- | --- |
| 1 · Profile & Clean | **CSV Profiler** | Inspects a CSV file: quality score, column distributions, correlations, and actionable recommendations. | [csv-profiler](https://github.com/maxin-dac/csv-profiler) |
| 1 · Profile & Clean | **CSV Cleaner** | Guided cleaning workflow for types, dates, approximate duplicates, and consistency rules, with controlled export. | [csv-cleaner](https://github.com/maxin-dac/csv-cleaner) |
| 2 · Contract & Generate | **Data Contract Studio** | Infers an editable YAML data contract from a sample and validates CSV files against it. | [data-contract-studio](https://github.com/maxin-dac/data-contract-studio) |
| 2 · Contract & Generate | **Synthetic Data Forge** | Generates synthetic datasets matching a data contract (types, bounds, patterns, allowed values, and null rates). | [synthetic-data-forge](https://github.com/maxin-dac/synthetic-data-forge) |
| 3 · Combine & Compare | **Merge Validator** | Simulates a join before running it in production: key coverage, cardinality, row inflation, and NULL leaks. | [merge-validator](https://github.com/maxin-dac/merge-validator) |
| 3 · Combine & Compare | **DataDiff Storyteller** | Compares two versions of a dataset and summarizes schema, volume, distribution, and anomaly changes. | [datadiff-storyteller](https://github.com/maxin-dac/datadiff-storyteller) |
| 4 · Protect & Comply | **Privacy Risk Lens** | Detects sensitive columns and evaluates re-identification risk (including k-anonymity). | [privacy-risk-lens](https://github.com/maxin-dac/privacy-risk-lens) |
| 4 · Protect & Comply | **PII Redactor** | Applies privacy transformations: masking, tokenization, generalization, and targeted k-anonymity. | [pii-redactor](https://github.com/maxin-dac/pii-redactor) |

## Shared workspace and workflow

Instead of downloading and re-uploading intermediate CSV or YAML files between apps, tools communicate through an in-session **Workspace** visible in the sidebar and on the Home hub:

1. **Save results from any tool:** use the *Save to workspace* section on a tool's Import or Export page to store a dataset or YAML data contract.
2. **Reuse them anywhere:** use *Load from workspace* in the next tool (or pick a pair of datasets in DataDiff Storyteller / Merge Validator).
3. **Track provenance:** each stored item keeps its name, dimensions, producing tool, and timestamp.

A typical workflow moves across the four phases in one session:

```text
1. Profile & Clean       CSV Profiler ──▶ CSV Cleaner
2. Contract & Generate   Data Contract Studio ──▶ Synthetic Data Forge
3. Combine & Compare     Merge Validator ──▶ DataDiff Storyteller
4. Protect & Comply      Privacy Risk Lens ──▶ PII Redactor
```

Switching tools from the sidebar clears the previous tool's working inputs so tools never interfere with one another, while your shared workspace items and selected language remain intact.

## Live demo

Try the app online

<p align="left">
  <a href="https://data-quality-suite.streamlit.app/" target="_blank">
    <img src="https://img.shields.io/badge/Open_Streamlit_Cloud-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Open Streamlit Cloud" />
  </a>
</p>

## Running locally

Requires **Python 3.11+**.

```bash
git clone https://github.com/maxin-dac/data-quality-suite.git
cd data-quality-suite

# Linux / macOS
python -m venv .venv
source .venv/bin/activate

# Windows (PowerShell)
# python -m venv .venv
# .venv\Scripts\Activate.ps1

pip install -r requirements.txt
streamlit run app.py
```

The app will open at `http://localhost:8501`.

## Running with Docker

```bash
docker build -t data-quality-suite .
docker run -p 8501:8501 data-quality-suite
```

## Project structure

```text
app.py                      # Main Streamlit entry point, sidebar navigation, and home hub
ui/                         # Shared header, view tabs, theming, and workspace panel
i18n/                       # Suite-level FR/EN translations
assets/                     # Suite and hub stylesheets
tools/
  registry.py               # Tool metadata, lifecycle phases, and lazy loaders
  csv_profiler/             # Bundled tool packages (pages, core logic, i18n, tests)
  csv_cleaner/
  data_contract_studio/
  synthetic_data_forge/
  merge_validator/
  datadiff_storyteller/
  privacy_risk_lens/
  pii_redactor/
.streamlit/config.toml      # Server and theme defaults (200 MB max upload, telemetry off)
```

To run the unit tests bundled across the tool cores:

```bash
python -m pytest tools -q
```

## Privacy and limitations

- **Local in-memory processing:** uploaded files stay in your local Streamlit session and are never sent to external services. Streamlit usage telemetry is disabled in `.streamlit/config.toml`.
- **Session lifetime:** the shared workspace lives in memory for the duration of your browser session and is cleared when the tab is closed or refreshed. Note that CSV Cleaner and Data Contract Studio also store a local resume file (`.streamlit/session_<tool>.json`) on disk when running locally.
- **File limits:** default server upload limit is 200 MB; individual tools may sample or cap large inputs to stay responsive (see each tool's repository for tool-specific limits).
- **Decision support:** quality scores, diff summaries, and privacy risk metrics are meant to guide human review and do not constitute formal legal or production certification.

## License

MIT License — see [LICENSE](LICENSE).

## Author

**Maxime NDACLEU** — Data Analyst & BI

[![GitHub](https://img.shields.io/badge/GitHub-maxin--dac-181717?style=flat&logo=github&logoColor=white)](https://github.com/maxin-dac)
![LinkedIn](https://img.shields.io/badge/LinkedIn-maximendacleu-0A66C2?style=flat&logo=linkedin&logoColor=white)
