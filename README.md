# PostgreSQL Backup Tool

A Python-based tool for creating incremental and full backups of PostgreSQL databases.

## Features

- Full database backups
- Incremental backups
- Automatic filename generation with timestamp (YYYYMMDD_HHMMSS format)
- Backup metadata tracking
- Old backup cleanup
- Database connection testing
- Cross-platform support (Windows, Linux, macOS)

## Prerequisites

- Python 3.7+
- PostgreSQL client tools (`pg_dump`)
- Access to a PostgreSQL database

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd postgres-backup-tool
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure environment variables:
```bash
cp .env.example .env
```

Edit `.env` file with your database connection details:
```env
DATABASE_URL=postgresql://username:password@localhost:5432/database_name
BACKUP_DIR=backups
PG_DUMP_PATH=pg_dump  # See Windows Configuration below
```

## Windows Configuration

On Windows, you need to specify the full path to `pg_dump.exe`. Common locations:

```env
# PostgreSQL 16
PG_DUMP_PATH=C:\Program Files\PostgreSQL\16\bin\pg_dump.exe

# PostgreSQL 15
PG_DUMP_PATH=C:\Program Files\PostgreSQL\15\bin\pg_dump.exe

# PostgreSQL 14
PG_DUMP_PATH=C:\Program Files\PostgreSQL\14\bin\pg_dump.exe
```

To find your PostgreSQL installation:
1. Check `C:\Program Files\PostgreSQL\`
2. Or search for `pg_dump.exe` in File Explorer
3. Or if PostgreSQL is in your PATH, you can use just `pg_dump`

## Usage

### Test Database Connection
```bash
python main.py --mode test
```

### Create Full Backup
```bash
python main.py --mode full
```

### Create Incremental Backup
```bash
python main.py --mode incremental
# or simply:
python main.py
```

### List All Backups
```bash
python main.py --mode list
```

### Clean Up Old Backups
Keep only the 10 most recent backups:
```bash
python main.py --mode cleanup --keep 10
```

### Custom Backup Directory
Override the default backup directory:
```bash
python main.py --mode full --backup-dir /path/to/custom/backup/dir
python main.py --mode incremental --backup-dir D:\MyBackups
```

### Verbose Output
Add `--verbose` flag for detailed logging:
```bash
python main.py --mode full --verbose
```

## Project Structure

```
postgres-backup-tool/
├── src/
│   ├── __init__.py
│   ├── config.py           # Environment configuration
│   ├── database.py         # Database connection handling
│   └── backup_manager.py   # Backup operations
├── backups/               # Default backup directory
├── main.py               # Entry point
├── requirements.txt      # Python dependencies
├── .env.example         # Example configuration
└── README.md           # This file
```

## Backup Files

- Backups are stored in the `backups/` directory by default
- Filename format: `YYYYMMDD_HHMMSS.sql` (e.g., `20250828_170702.sql`)
- Metadata is stored in `backups/.backup_metadata.json`

## How It Works

### Full Backup
Creates a complete dump of the entire database including:
- Schema (tables, views, functions, etc.)
- Data
- Indexes
- Constraints

### Incremental Backup
Currently creates a data-only backup with:
- INSERT statements for all data
- Column names included for clarity
- Based on the last full backup

Note: True incremental backups (only changed data) require additional setup like WAL archiving or logical replication.

## Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `DATABASE_URL` | PostgreSQL connection URL | - | Yes |
| `BACKUP_DIR` | Directory to store backups | `backups` | No |
| `PG_DUMP_PATH` | Path to pg_dump executable | `pg_dump` | No* |

*Required on Windows if PostgreSQL is not in PATH

## Troubleshooting

### "The system cannot find the file specified" (Windows)
This error means `pg_dump.exe` cannot be found. Solution:
1. Find your PostgreSQL installation directory
2. Update `PG_DUMP_PATH` in `.env` with the full path to `pg_dump.exe`

### "FATAL: password authentication failed"
Check your `DATABASE_URL` credentials are correct.

### "could not connect to server"
Ensure:
- PostgreSQL server is running
- Host and port in `DATABASE_URL` are correct
- Firewall allows the connection

## Security Notes

- Never commit `.env` file to version control
- Use strong passwords for database connections
- Restrict access to backup files
- Consider encrypting sensitive backups

## Dependencies

- `psycopg2-binary`: PostgreSQL adapter for Python
- `python-dotenv`: Environment variable management

## License

MIT

## Contributing

Pull requests are welcome. For major changes, please open an issue first to discuss what you would like to change.