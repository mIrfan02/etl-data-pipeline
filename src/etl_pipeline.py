import csv
import hashlib
import logging
import sys
from datetime import datetime
from typing import Dict, List, Tuple, Optional

import psycopg2


class ETLHasher:
    @staticmethod
    def generate_hash(record: Dict, exclude_keys: List[str] = None) -> str:
        if exclude_keys is None:
            exclude_keys = ['record_hash', 'last_updated', 'created_at']

        filtered = {k: str(v) for k, v in record.items() if k not in exclude_keys}
        hash_string = ''.join(f"{k}:{v}" for k, v in sorted(filtered.items()))
        return hashlib.sha256(hash_string.encode()).hexdigest()


class DatabaseConnection:
    def __init__(self, config: Dict):
        self.config = config
        self.connection = None
        self.cursor = None
        self.logger = logging.getLogger(__name__)

    def connect(self) -> bool:
        try:
            self.connection = psycopg2.connect(**self.config)
            self.cursor = self.connection.cursor()
            self.logger.info("Database connected")
            return True
        except psycopg2.Error as e:
            self.logger.error(f"Connection failed: {e}")
            return False

    def disconnect(self):
        if self.cursor:
            self.cursor.close()
        if self.connection:
            self.connection.close()
        self.logger.info("Database disconnected")

    def commit(self):
        if self.connection:
            self.connection.commit()

    def rollback(self):
        if self.connection:
            self.connection.rollback()


class CSVDataReader:
    def __init__(self, logger: logging.Logger):
        self.logger = logger

    def read_csv(self, file_path: str) -> List[Dict]:
        try:
            records = []
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                records = list(reader)
            self.logger.info(f"Read {len(records)} records from {file_path}")
            return records
        except Exception as e:
            self.logger.error(f"Error reading CSV: {e}")
            raise


class ETLPipeline:
    def __init__(self, db_config: Dict, log_file: str):
        self.db_config = db_config
        self.logger = self._setup_logging(log_file)
        self.db = DatabaseConnection(db_config)
        self.csv_reader = CSVDataReader(self.logger)

        self.stats = {
            'records_read': 0,
            'records_inserted': 0,
            'records_updated': 0,
            'records_skipped': 0
        }
        self.start_time = None
        self.end_time = None
        self.audit_log_id = None

    def _setup_logging(self, log_file: str) -> logging.Logger:
        logger = logging.getLogger(__name__)
        logger.setLevel(logging.INFO)

        fh = logging.FileHandler(log_file)
        fh.setLevel(logging.INFO)

        ch = logging.StreamHandler(sys.stdout)
        ch.setLevel(logging.INFO)

        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
        fh.setFormatter(formatter)
        ch.setFormatter(formatter)

        logger.addHandler(fh)
        logger.addHandler(ch)
        return logger

    def create_audit_log(self) -> bool:
        try:
            self.db.cursor.execute("""
                INSERT INTO etl_audit_log (pipeline_name, execution_start, status)
                VALUES (%s, %s, %s) RETURNING log_id
            """, ('customer_incremental_load', datetime.now(), 'RUNNING'))

            self.audit_log_id = self.db.cursor.fetchone()[0]
            self.db.commit()
            self.logger.info(f"Audit log created: ID {self.audit_log_id}")
            return True
        except psycopg2.Error as e:
            self.logger.error(f"Failed to create audit log: {e}")
            return False

    def update_audit_log(self, status: str, error_msg: str = None):
        try:
            execution_time = (self.end_time - self.start_time).total_seconds()

            self.db.cursor.execute("""
                UPDATE etl_audit_log
                SET execution_end = %s,
                    records_read = %s,
                    records_inserted = %s,
                    records_updated = %s,
                    records_skipped = %s,
                    status = %s,
                    error_message = %s,
                    execution_time_seconds = %s
                WHERE log_id = %s
            """, (
                datetime.now(),
                self.stats['records_read'],
                self.stats['records_inserted'],
                self.stats['records_updated'],
                self.stats['records_skipped'],
                status,
                error_msg,
                execution_time,
                self.audit_log_id
            ))
            self.db.commit()
            self.logger.info(f"Audit log updated: Status={status}")
        except psycopg2.Error as e:
            self.logger.error(f"Failed to update audit log: {e}")

    def get_existing_record(self, email: str) -> Tuple[bool, int, Optional[str]]:
        try:
            self.db.cursor.execute(
                "SELECT customer_id, record_hash FROM customers WHERE email = %s",
                (email,)
            )
            result = self.db.cursor.fetchone()
            if result:
                return (True, result[0], result[1])
            return (False, None, None)
        except psycopg2.Error as e:
            self.logger.error(f"Error checking record: {e}")
            raise

    def insert_record(self, record: Dict):
        try:
            record_hash = ETLHasher.generate_hash(record)
            self.db.cursor.execute("""
                INSERT INTO customers (customer_name, email, phone, city, salary, record_hash)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                record.get('customer_name'),
                record.get('email'),
                record.get('phone'),
                record.get('city'),
                float(record.get('salary', 0)),
                record_hash
            ))
            self.stats['records_inserted'] += 1
        except psycopg2.Error as e:
            self.logger.error(f"Error inserting record: {e}")
            raise

    def update_record(self, email: str, record: Dict):
        try:
            record_hash = ETLHasher.generate_hash(record)
            self.db.cursor.execute("""
                UPDATE customers
                SET customer_name = %s,
                    phone = %s,
                    city = %s,
                    salary = %s,
                    record_hash = %s,
                    last_updated = CURRENT_TIMESTAMP
                WHERE email = %s
            """, (
                record.get('customer_name'),
                record.get('phone'),
                record.get('city'),
                float(record.get('salary', 0)),
                record_hash,
                email
            ))
            self.stats['records_updated'] += 1
        except psycopg2.Error as e:
            self.logger.error(f"Error updating record: {e}")
            raise

    def process_incremental_load(self, records: List[Dict]):
        self.logger.info("\n" + "="*60)
        self.logger.info("INCREMENTAL LOAD PROCESSING")
        self.logger.info("="*60)

        for idx, record in enumerate(records, 1):
            try:
                email = record.get('email')
                if not email:
                    self.logger.warning(f"[{idx}/{len(records)}] SKIPPED: No email")
                    continue

                exists, customer_id, existing_hash = self.get_existing_record(email)
                new_hash = ETLHasher.generate_hash(record)

                if not exists:
                    self.insert_record(record)
                    self.logger.info(f"[{idx}/{len(records)}] INSERT: {email}")
                elif existing_hash != new_hash:
                    self.update_record(email, record)
                    self.logger.info(f"[{idx}/{len(records)}] UPDATE: {email}")
                else:
                    self.stats['records_skipped'] += 1
                    self.logger.debug(f"[{idx}/{len(records)}] SKIP: {email}")

            except Exception as e:
                self.logger.error(f"Error processing record {idx}: {e}")
                continue

        self.db.commit()
        self.logger.info("="*60 + "\n")

    def print_summary(self):
        duration = (self.end_time - self.start_time).total_seconds()
        total = sum(self.stats.values())

        print(f"\n{'='*55}")
        print(f"{'ETL EXECUTION SUMMARY':^55}")
        print(f"{'='*55}")
        print(f"Records Read:      {self.stats['records_read']:>40}")
        print(f"Records Inserted:  {self.stats['records_inserted']:>40}")
        print(f"Records Updated:   {self.stats['records_updated']:>40}")
        print(f"Records Skipped:   {self.stats['records_skipped']:>40}")
        print(f"Total Processed:   {total:>40}")
        print(f"Execution Time:    {duration:>38.3f}s")
        print(f"{'='*55}\n")

    def run(self, csv_file: str) -> bool:
        self.start_time = datetime.now()

        try:
            if not self.db.connect():
                return False

            if not self.create_audit_log():
                return False

            records = self.csv_reader.read_csv(csv_file)
            self.stats['records_read'] = len(records)

            self.process_incremental_load(records)

            self.end_time = datetime.now()
            self.update_audit_log('SUCCESS')
            self.print_summary()

            self.logger.info("ETL Pipeline completed successfully\n")
            return True

        except Exception as e:
            self.end_time = datetime.now()
            self.update_audit_log('FAILED', str(e))
            self.logger.error(f"ETL Pipeline failed: {e}\n")
            return False
        finally:
            self.db.disconnect()