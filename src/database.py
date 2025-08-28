import psycopg2
from psycopg2 import sql
import logging


class DatabaseConnection:
    def __init__(self, config):
        self.config = config
        self.connection = None
        self.logger = logging.getLogger(__name__)
    
    def connect(self):
        try:
            conn_params = self.config.get_connection_params()
            self.connection = psycopg2.connect(**conn_params)
            self.logger.info(f"Connected to database: {self.config.db_name}")
            return self.connection
        except psycopg2.Error as e:
            self.logger.error(f"Database connection failed: {e}")
            raise
    
    def disconnect(self):
        if self.connection:
            self.connection.close()
            self.logger.info("Database connection closed")
    
    def test_connection(self):
        try:
            conn = self.connect()
            cursor = conn.cursor()
            cursor.execute("SELECT version()")
            version = cursor.fetchone()[0]
            cursor.close()
            self.disconnect()
            self.logger.info(f"PostgreSQL version: {version}")
            return True
        except Exception as e:
            self.logger.error(f"Connection test failed: {e}")
            return False
    
    def get_database_size(self):
        try:
            conn = self.connect()
            cursor = conn.cursor()
            cursor.execute(
                sql.SQL("SELECT pg_database_size(%s)"),
                [self.config.db_name]
            )
            size = cursor.fetchone()[0]
            cursor.close()
            self.disconnect()
            return size
        except Exception as e:
            self.logger.error(f"Failed to get database size: {e}")
            return None