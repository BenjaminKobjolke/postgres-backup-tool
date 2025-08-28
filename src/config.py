import os
from dotenv import load_dotenv
from urllib.parse import urlparse


class Config:
    def __init__(self):
        load_dotenv()
        self.database_url = os.getenv('DATABASE_URL')
        
        if not self.database_url:
            raise ValueError("DATABASE_URL not found in environment variables")
        
        self._parse_database_url()
        self.backup_dir = os.getenv('BACKUP_DIR', 'backups')
        self.pg_dump_path = os.getenv('PG_DUMP_PATH', 'pg_dump')
    
    def _parse_database_url(self):
        parsed = urlparse(self.database_url)
        
        self.db_host = parsed.hostname
        self.db_port = parsed.port or 5432
        self.db_name = parsed.path[1:] if parsed.path else None
        self.db_user = parsed.username
        self.db_password = parsed.password
        
        if not all([self.db_host, self.db_name, self.db_user]):
            raise ValueError("Invalid DATABASE_URL format")
    
    def get_connection_params(self):
        return {
            'host': self.db_host,
            'port': self.db_port,
            'database': self.db_name,
            'user': self.db_user,
            'password': self.db_password
        }