import sys
import logging
import argparse
from src.config import Config
from src.database import DatabaseConnection
from src.backup_manager import BackupManager


def setup_logging(verbose=False):
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )


def main():
    parser = argparse.ArgumentParser(description='PostgreSQL Backup Tool')
    parser.add_argument(
        '--mode',
        choices=['full', 'incremental', 'test', 'list', 'cleanup'],
        default='incremental',
        help='Backup mode (default: incremental)'
    )
    parser.add_argument(
        '--keep',
        type=int,
        default=10,
        help='Number of backups to keep during cleanup (default: 10)'
    )
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )
    parser.add_argument(
        '--backup-dir',
        type=str,
        help='Override backup directory path'
    )
    
    args = parser.parse_args()
    
    setup_logging(args.verbose)
    logger = logging.getLogger(__name__)
    
    try:
        logger.info("Initializing PostgreSQL Backup Tool")
        
        config = Config()
        
        # Override backup directory if specified
        if args.backup_dir:
            config.backup_dir = args.backup_dir
            logger.info(f"Using custom backup directory: {args.backup_dir}")
        
        if args.mode == 'test':
            db = DatabaseConnection(config)
            if db.test_connection():
                logger.info("Database connection successful!")
                size = db.get_database_size()
                if size:
                    size_mb = size / (1024 * 1024)
                    logger.info(f"Database size: {size_mb:.2f} MB")
            else:
                logger.error("Database connection failed!")
                sys.exit(1)
        
        elif args.mode in ['full', 'incremental']:
            backup_manager = BackupManager(config)
            
            if args.mode == 'full':
                backup_file = backup_manager.create_full_backup()
                logger.info(f"Full backup completed: {backup_file}")
            else:
                backup_file = backup_manager.create_incremental_backup()
                logger.info(f"Incremental backup completed: {backup_file}")
        
        elif args.mode == 'list':
            backup_manager = BackupManager(config)
            backups = backup_manager.list_backups()
            
            if not backups:
                logger.info("No backups found")
            else:
                logger.info(f"Found {len(backups)} backup(s):")
                for backup in backups:
                    size_mb = backup['size'] / (1024 * 1024)
                    logger.info(
                        f"  - {backup['filename']} "
                        f"[{backup['type']}] "
                        f"({size_mb:.2f} MB) "
                        f"- {backup['timestamp']}"
                    )
        
        elif args.mode == 'cleanup':
            backup_manager = BackupManager(config)
            backup_manager.cleanup_old_backups(keep_count=args.keep)
            logger.info(f"Cleanup completed. Kept {args.keep} most recent backups.")
        
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()