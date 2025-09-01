import os
import subprocess
import logging
from datetime import datetime
import json
from pathlib import Path


class BackupManager:
    def __init__(self, config):
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.backup_metadata_file = os.path.join(self.config.backup_dir, '.backup_metadata.json')
        self._ensure_backup_directory()
    
    def _ensure_backup_directory(self):
        Path(self.config.backup_dir).mkdir(parents=True, exist_ok=True)
        self.logger.info(f"Backup directory ready: {self.config.backup_dir}")
    
    def _get_backup_filename(self):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{timestamp}.sql"
    
    def _load_metadata(self):
        if os.path.exists(self.backup_metadata_file):
            try:
                with open(self.backup_metadata_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                self.logger.warning(f"Failed to load metadata: {e}")
        return {'backups': [], 'last_backup': None}
    
    def _save_metadata(self, metadata):
        try:
            with open(self.backup_metadata_file, 'w') as f:
                json.dump(metadata, f, indent=2, default=str)
        except Exception as e:
            self.logger.error(f"Failed to save metadata: {e}")
    
    def _build_pg_dump_command(self, output_file, is_incremental=False):
        cmd = [
            self.config.pg_dump_path,
            f'--host={self.config.db_host}',
            f'--port={self.config.db_port}',
            f'--username={self.config.db_user}',
            f'--dbname={self.config.db_name}',
            '--no-password',
            '--verbose',
            '--format=plain',
            '--encoding=UTF8'
        ]
        
        if is_incremental:
            metadata = self._load_metadata()
            if metadata['last_backup']:
                cmd.extend([
                    '--data-only',
                    '--inserts',
                    '--column-inserts'
                ])
        else:
            # For full backups, include schema with DROP and CREATE statements
            cmd.extend([
                '--clean',  # Include DROP statements
                '--create',  # Include CREATE DATABASE statement
                '--if-exists',  # Use IF EXISTS in DROP statements
                '--no-owner',  # Don't output ownership commands
                '--no-privileges',  # Don't output privilege commands
                '--inserts',  # Use INSERT statements instead of COPY
                '--column-inserts'  # Include column names in INSERT statements
            ])
        
        cmd.extend([
            f'--file={output_file}'
        ])
        
        return cmd
    
    def create_full_backup(self):
        filename = self._get_backup_filename()
        output_file = os.path.join(self.config.backup_dir, filename)
        
        self.logger.info(f"Starting full backup to: {filename}")
        
        env = os.environ.copy()
        env['PGPASSWORD'] = self.config.db_password
        
        cmd = self._build_pg_dump_command(output_file, is_incremental=False)
        
        try:
            result = subprocess.run(
                cmd,
                env=env,
                capture_output=True,
                text=True,
                check=True
            )
            
            file_size = os.path.getsize(output_file)
            
            metadata = self._load_metadata()
            backup_info = {
                'filename': filename,
                'timestamp': datetime.now().isoformat(),
                'type': 'full',
                'size': file_size,
                'status': 'success'
            }
            metadata['backups'].append(backup_info)
            metadata['last_backup'] = backup_info
            metadata['last_full_backup'] = backup_info
            self._save_metadata(metadata)
            
            self.logger.info(f"Full backup completed: {filename} ({file_size} bytes)")
            return output_file
            
        except subprocess.CalledProcessError as e:
            self.logger.error(f"Backup failed: {e.stderr}")
            if os.path.exists(output_file):
                os.remove(output_file)
            raise
        except FileNotFoundError as e:
            self.logger.error(f"pg_dump not found. Please check PG_DUMP_PATH in .env file.")
            self.logger.error(f"Current path: {self.config.pg_dump_path}")
            self.logger.error(f"On Windows, use full path like: C:\\Program Files\\PostgreSQL\\16\\bin\\pg_dump.exe")
            if os.path.exists(output_file):
                os.remove(output_file)
            raise
        except Exception as e:
            self.logger.error(f"Unexpected error during backup: {e}")
            if os.path.exists(output_file):
                os.remove(output_file)
            raise
    
    def create_incremental_backup(self):
        metadata = self._load_metadata()
        
        if not metadata.get('last_full_backup'):
            self.logger.info("No full backup found. Creating full backup first.")
            return self.create_full_backup()
        
        filename = self._get_backup_filename()
        output_file = os.path.join(self.config.backup_dir, filename)
        
        self.logger.info(f"Starting incremental backup to: {filename}")
        
        env = os.environ.copy()
        env['PGPASSWORD'] = self.config.db_password
        
        cmd = self._build_pg_dump_command(output_file, is_incremental=True)
        
        try:
            result = subprocess.run(
                cmd,
                env=env,
                capture_output=True,
                text=True,
                check=True
            )
            
            file_size = os.path.getsize(output_file)
            
            backup_info = {
                'filename': filename,
                'timestamp': datetime.now().isoformat(),
                'type': 'incremental',
                'size': file_size,
                'status': 'success',
                'base_backup': metadata['last_full_backup']['filename']
            }
            metadata['backups'].append(backup_info)
            metadata['last_backup'] = backup_info
            self._save_metadata(metadata)
            
            self.logger.info(f"Incremental backup completed: {filename} ({file_size} bytes)")
            return output_file
            
        except subprocess.CalledProcessError as e:
            self.logger.error(f"Incremental backup failed: {e.stderr}")
            if os.path.exists(output_file):
                os.remove(output_file)
            raise
        except FileNotFoundError as e:
            self.logger.error(f"pg_dump not found. Please check PG_DUMP_PATH in .env file.")
            self.logger.error(f"Current path: {self.config.pg_dump_path}")
            self.logger.error(f"On Windows, use full path like: C:\\Program Files\\PostgreSQL\\16\\bin\\pg_dump.exe")
            if os.path.exists(output_file):
                os.remove(output_file)
            raise
        except Exception as e:
            self.logger.error(f"Unexpected error during incremental backup: {e}")
            if os.path.exists(output_file):
                os.remove(output_file)
            raise
    
    def list_backups(self):
        metadata = self._load_metadata()
        return metadata.get('backups', [])
    
    def cleanup_old_backups(self, keep_count=10):
        metadata = self._load_metadata()
        backups = metadata.get('backups', [])
        
        if len(backups) <= keep_count:
            self.logger.info("No old backups to clean up")
            return
        
        backups_to_remove = backups[:-keep_count]
        
        for backup in backups_to_remove:
            file_path = os.path.join(self.config.backup_dir, backup['filename'])
            if os.path.exists(file_path):
                try:
                    os.remove(file_path)
                    self.logger.info(f"Removed old backup: {backup['filename']}")
                except Exception as e:
                    self.logger.error(f"Failed to remove {backup['filename']}: {e}")
        
        metadata['backups'] = backups[-keep_count:]
        self._save_metadata(metadata)
        self.logger.info(f"Cleanup completed. Kept {keep_count} most recent backups.")