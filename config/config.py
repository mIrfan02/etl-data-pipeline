import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent

DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'etl_demo_db',
    'user': 'postgres',
    'password': 'root'
}

DATA_DIR = PROJECT_ROOT / 'data'
LOGS_DIR = PROJECT_ROOT / 'logs'
DOCS_DIR = PROJECT_ROOT / 'docs'

SOURCE_CSV = DATA_DIR / 'source_data.csv'
UPDATED_CSV = DATA_DIR / 'source_data_updated.csv'
ETL_LOG_FILE = LOGS_DIR / 'etl_execution.log'
SQL_SCHEMA_FILE = DOCS_DIR / 'schema.sql'

for directory in [DATA_DIR, LOGS_DIR, DOCS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)