# Reproducible Day 3 run command (Windows PowerShell)
$ErrorActionPreference = "Stop"

python -m src.day3_experiment
python -m unittest discover -s tests -v
