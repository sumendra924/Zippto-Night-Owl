# Reproducible Day 1 run command (Windows PowerShell)
$ErrorActionPreference = "Stop"

python -m src.clean_data
python -m unittest discover -s tests -v
