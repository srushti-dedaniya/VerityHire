# VerityHire — PostgreSQL Backup & Recovery Strategy

> **Safety Rule:** Never run destructive restore commands (`--clean`, `DROP DATABASE`, `TRUNCATE`) against production or active development databases without a verified backup and explicit approval.

## 1. Recommended Backup Schedule & Retention

- **Daily logical backups** (`pg_dump -Fc`) retained for **30 days**.
- **Weekly archive backups** retained for **90 days**.
- **Pre-migration snapshots** before every `alembic upgrade head` release.
- Store backups outside the application server in an encrypted private bucket (AES-256 / SSE-KMS) with versioning enabled.

## 2. Create a Backup (Windows PowerShell)

```powershell
# Set timestamped output path outside the Git repo
$Stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$BackupFile = "D:\VerityHireBackups\verityhire_$Stamp.dump"
New-Item -ItemType Directory -Force -Path (Split-Path $BackupFile) | Out-Null

# Custom compressed PostgreSQL format (safe for pg_restore)
pg_dump -h localhost -p 5432 -U postgres -Fc -d verityhire -f $BackupFile

# Verify archive integrity without touching any database
pg_restore --list $BackupFile | Select-Object -First 20
```

## 3. Restore to a Fresh Verification Database (Windows PowerShell)

Always test restores into a **separate** temporary database first:

```powershell
# 1. Create isolated verification DB
createdb -h localhost -p 5432 -U postgres verityhire_restore_check

# 2. Restore archive into the verification DB
pg_restore -h localhost -p 5432 -U postgres --no-owner --no-privileges -d verityhire_restore_check $BackupFile

# 3. Spot-check table count and Alembic revision
psql -h localhost -p 5432 -U postgres -d verityhire_restore_check -c "SELECT version_num FROM alembic_version;"
psql -h localhost -p 5432 -U postgres -d verityhire_restore_check -c "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public';"

# 4. Drop only the temporary check DB after verification succeeds
# dropdb -h localhost -p 5432 -U postgres verityhire_restore_check
```

## 4. Private Uploaded File Storage Backup

PostgreSQL backups do **not** include binary files stored under `Backend/storage/` (`resumes/`, `reports/`, recordings, submissions). Back up `Backend/storage/` (or enable S3 bucket versioning + cross-region replication when `STORAGE_BACKEND=s3`) on the same schedule.
