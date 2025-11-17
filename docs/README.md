# ETL Pipeline - Incremental Data Loading

## Overview

Production-grade ETL pipeline implementing incremental data loading with hash-based change detection.

**Features:**
- Incremental loading (process only new/changed records)
- SHA-256 hash-based change detection
- Upsert logic (INSERT/UPDATE/SKIP)
- Audit logging with execution metrics
- Transaction management and error handling

## Installation

### Prerequisites
- Python 3.7+
- PostgreSQL 10+

### Setup

```bash
pip install psycopg2-binary
```

Verify PostgreSQL:
```bash
psql -U postgres -h localhost -c "SELECT 1"
```

If PostgreSQL not running:
- macOS: `brew services start postgresql`
- Linux: `sudo systemctl start postgresql`

## Quick Start

```bash
python main.py
```

Expected output:
- Run 1: Initial load (5 records inserted)
- Run 2: Incremental load (2 updated, 3 skipped, 2 inserted)
- Results display

## How It Works

### Phase 1: Database Setup
- Drops existing database
- Creates fresh database
- Loads schema

### Phase 2: Initial Load
```
Read CSV → Generate Hash → INSERT all records
Result: 5 inserted, 0 updated, 0 skipped
```

### Phase 3: Incremental Load
```
Read CSV → For each record:
  ├─ Check if exists
  ├─ If NEW → INSERT
  ├─ If CHANGED → UPDATE
  └─ If SAME → SKIP
Result: 2 inserted, 2 updated, 3 skipped
```

## Database Schema

### customers Table
- customer_id: Primary key
- customer_name: Customer name
- email: Unique email (lookup key)
- phone: Phone number
- city: City
- salary: Annual salary
- record_hash: SHA-256 hash for change detection
- last_updated: Last modification timestamp
- created_at: Creation timestamp

### etl_audit_log Table
- log_id: Primary key
- pipeline_name: Pipeline identifier
- execution_start/end: Execution timestamps
- records_read/inserted/updated/skipped: Metrics
- status: SUCCESS/FAILED
- error_message: Error details
- execution_time_seconds: Total time

## Customization

### Change Database Credentials

Edit `config/config.py`:
```python
DB_CONFIG = {
    'host': 'your_host',
    'database': 'your_db',
    'user': 'your_user',
    'password': 'your_password'
}
```

### Use Your Own Data

Replace `data/source_data.csv` with your CSV. Keep same format:
```csv
customer_id,customer_name,email,phone,city,salary
```

## Scheduling

### Linux/macOS (Cron)

```bash
crontab -e
# Add: 0 2 * * * cd /path/to/etl_project && python main.py
```

### Windows (Task Scheduler)

1. Open Task Scheduler
2. Create Basic Task
3. Set trigger: Daily 2:00 AM
4. Set action: `python main.py` in project directory

## Troubleshooting

### Connection refused
```bash
psql -U postgres -h localhost -c "SELECT 1"
brew services start postgresql    # macOS
sudo systemctl start postgresql   # Linux
```

### psycopg2 not found
```bash
pip install psycopg2-binary
```

### File not found
```bash
ls -la data/
# Should show source_data.csv and source_data_updated.csv
```

### Permission denied on logs
```bash
chmod 755 logs/
```

## Project Files

- main.py: Entry point (200 lines)
- src/etl_pipeline.py: Core ETL engine (290 lines)
- config/config.py: Configuration (25 lines)
- docs/schema.sql: Database schema (35 lines)

Total: ~550 lines of code

## Learning Outcomes

**Incremental Loading**: Load only new/changed records, skip unchanged

**Change Detection**: Use hash records for efficient comparison

**Upsert Operations**: Smart INSERT/UPDATE/SKIP logic with atomic transactions

**Audit Logging**: Track all executions with metrics for debugging

## Real-World Applications

- Data warehouse population
- Customer master data sync
- Transaction processing
- Inventory updates
- Analytics data preparation

## Production Deployment

Before production:
- Add retry logic for failed records
- Implement dead letter queue
- Set up alerting for failures
- Add monitoring and dashboards
- Use environment variables for credentials
- Implement connection pooling
- Consider data partitioning

## Version

1.0.0 - Production Ready