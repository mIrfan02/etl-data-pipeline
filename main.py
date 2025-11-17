#!/usr/bin/env python3
import sys
import shutil
import psycopg2
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / 'src'))
sys.path.insert(0, str(Path(__file__).parent / 'config'))

from config import DB_CONFIG, SOURCE_CSV, ETL_LOG_FILE, SQL_SCHEMA_FILE
from etl_pipeline import ETLPipeline, DatabaseConnection


def setup_database(db_config, schema_file):
    print("\n" + "="*70)
    print("DATABASE SETUP")
    print("="*70)

    try:
        import psycopg2

        temp_config = db_config.copy()
        temp_config['database'] = 'postgres'

        conn = psycopg2.connect(**temp_config)
        conn.autocommit = True
        cursor = conn.cursor()

        cursor.execute(f"DROP DATABASE IF EXISTS {db_config['database']}")
        print(f"Dropped database: {db_config['database']}")

        cursor.execute(f"CREATE DATABASE {db_config['database']}")
        print(f"Created database: {db_config['database']}")

        cursor.close()
        conn.close()

        conn = psycopg2.connect(**db_config)
        cursor = conn.cursor()

        with open(schema_file, 'r') as f:
            schema_sql = f.read()

        cursor.execute(schema_sql)
        conn.commit()
        print("Schema initialized")

        cursor.close()
        conn.close()
        return True

    except Exception as e:
        print(f"ERROR: Database setup failed: {e}")
        return False


def main():
    print("\n" + "="*70)
    print("ETL PIPELINE - INCREMENTAL DATA LOADING")
    print("="*70 + "\n")

    if not setup_database(DB_CONFIG, SQL_SCHEMA_FILE):
        sys.exit(1)

    print("\n" + "="*70)
    print("RUN 1: INITIAL LOAD")
    print("="*70 + "\n")

    pipeline1 = ETLPipeline(DB_CONFIG, str(ETL_LOG_FILE))
    if not pipeline1.run(str(SOURCE_CSV)):
        sys.exit(1)

    print("\n" + "="*70)
    print("RUN 2: INCREMENTAL LOAD")
    print("="*70 + "\n")

    shutil.copy(
        str(Path(__file__).parent / 'data' / 'source_data_updated.csv'),
        str(SOURCE_CSV)
    )
    print("Source data updated\n")

    pipeline2 = ETLPipeline(DB_CONFIG, str(ETL_LOG_FILE))
    if not pipeline2.run(str(SOURCE_CSV)):
        sys.exit(1)

    print("\n" + "="*70)
    print("RESULTS")
    print("="*70 + "\n")

    db = DatabaseConnection(DB_CONFIG)
    if db.connect():
        print("CUSTOMERS TABLE:")
        print("-" * 70)
        db.cursor.execute("""
            SELECT customer_id, customer_name, email, city, salary
            FROM customers ORDER BY customer_id
        """)

        for row in db.cursor.fetchall():
            print(f"  {row[0]} | {row[1]:<20} | {row[2]:<30} | {row[3]:<12} | ${row[4]:>10,.2f}")

        print("\n\nAUDIT LOG:")
        print("-" * 70)
        db.cursor.execute("""
            SELECT log_id, records_read, records_inserted,
                   records_updated, records_skipped, status
            FROM etl_audit_log ORDER BY log_id
        """)

        for row in db.cursor.fetchall():
            print(f"  Log {row[0]}: Read={row[1]} Insert={row[2]} Update={row[3]} Skip={row[4]} | {row[5]}")

        db.disconnect()

    print("\n" + "="*70)
    print("COMPLETE!")
    print("="*70)
    print(f"Log file: {ETL_LOG_FILE}\n")


if __name__ == '__main__':
    main()