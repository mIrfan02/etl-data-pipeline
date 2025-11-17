# Setup & Installation Guide

## Requirements

- Python 3.7+
- PostgreSQL 10+

## Step 1: Create Project Structure

Create a folder `etl_project` with this structure:

```
etl_project/
├── main.py
├── config/config.py
├── src/etl_pipeline.py
├── data/source_data.csv
├── data/source_data_updated.csv
├── docs/schema.sql
├── docs/README.md
└── logs/ (empty)
```

## Step 2: Download Files

Download each file from the artifacts:
1. `1_main.py` → Save as `main.py`
2. `2_config.py` → Save as `config/config.py`
3. `3_etl_pipeline.py` → Save as `src/etl_pipeline.py`
4. `4_source_data.csv` → Save as `data/source_data.csv`
5. `5_source_data_updated.csv` → Save as `data/source_data_updated.csv`
6. `6_schema.sql` → Save as `docs/schema.sql`
7. `7_README.md` → Save as `docs/README.md`

## Step 3: Install Dependencies

```bash
pip install psycopg2-binary
```

## Step 4: Verify PostgreSQL

```bash
psql -U postgres -h localhost -c "SELECT 1"
```

Expected output: `1`

If connection fails, start PostgreSQL:
- **macOS**: `brew services start postgresql`
- **Linux**: `sudo systemctl start postgresql`
- **Windows**: Start PostgreSQL from Services

## Step 5: Run Pipeline

```bash
cd etl_project
python main.py
```

## Step 6: Check Results

View logs:
```bash
tail logs/etl_execution.log
```

Query database:
```bash
psql -U postgres -d etl_demo_db -c "SELECT * FROM customers;"
```

## Expected Output

### Run 1 (Initial Load)
```
Records Read:      5
Records Inserted:  5
Records Updated:   0
Records Skipped:   0
Execution Time:    0.234s
```

### Run 2 (Incremental Load)
```
Records Read:      7
Records Inserted:  2
Records Updated:   2
Records Skipped:   3
Execution Time:    0.198s
```

## Troubleshooting

### PostgreSQL Connection Failed
```bash
# macOS
brew services start postgresql

# Linux
sudo systemctl start postgresql

# Verify
psql -U postgres -h localhost -c "SELECT 1"
```

### psycopg2-binary Not Found
```bash
pip install psycopg2-binary
```

### Database Already Exists
Script automatically drops and recreates database

### File Not Found
Verify directory structure:
```bash
ls -la data/
ls -la config/
ls -la src/
ls -la docs/
```

### Permission Denied on Logs
```bash
chmod 755 logs/
chmod 755 logs/*.log
```

### Port 5432 Already in Use
PostgreSQL already running or other service using port. Check:
```bash
lsof -i :5432    # macOS/Linux
netstat -an      # Windows
```

## Configuration

### Change Database Host

Edit `config/config.py`:
```python
DB_CONFIG = {
    'host': '192.168.1.100',  # Change this
    'port': 5432,
    'database': 'etl_demo_db',
    'user': 'postgres',
    'password': 'postgres'
}
```

### Change Database Name

Edit `config/config.py`:
```python
'database': 'your_db_name'
```

### Use Different PostgreSQL User

Edit `config/config.py`:
```python
'user': 'your_username',
'password': 'your_password'
```

## Quick Reference

```bash
# Install
pip install psycopg2-binary

# Run
python main.py

# View logs
tail logs/etl_execution.log

# Query database
psql -U postgres -d etl_demo_db -c "SELECT * FROM customers;"

# Reset database
psql -U postgres -c "DROP DATABASE etl_demo_db"

# Check PostgreSQL status
psql -U postgres -h localhost -c "SELECT 1"
```

## Files Included

- **main.py**: Entry point executable
- **config/config.py**: Configuration settings
- **src/etl_pipeline.py**: Core ETL engine
- **data/source_data.csv**: Initial test data (5 records)
- **data/source_data_updated.csv**: Updated test data (7 records)
- **docs/schema.sql**: Database schema
- **docs/README.md**: Full documentation

## Next Steps

1. Create project structure
2. Download files
3. Install psycopg2-binary
4. Run `python main.py`
5. Check logs and database results
6. Customize for your data

---

**Ready?** Run: `python main.py`