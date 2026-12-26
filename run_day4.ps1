# Reproducible Day 4 build + QA tests (Windows PowerShell)
$ErrorActionPreference = "Stop"

python -m src.day4_dashboard_data
python -m unittest discover -s tests -v

# To launch the interactive dashboard locally:
#   streamlit run app.py
