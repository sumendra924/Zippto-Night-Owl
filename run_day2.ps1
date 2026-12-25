# Reproducible Day 2 run command (Windows PowerShell)
# To run live MySQL 8 queries after creating .env with MYSQL_* credentials:
#   python -m src.load_mysql
$ErrorActionPreference = "Stop"

python -m src.day2_analysis
python -m unittest discover -s tests -v
