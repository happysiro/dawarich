# Dawarich with S3 Backup

This repository contains the Docker Compose setup for [Dawarich](https://github.com/Freika/dawarich), a self-hosted location history server, enhanced with automated S3 backups for the PostgreSQL database.

## Architecture

*   **dawarich_app**: The main Rails application.
*   **dawarich_db**: PostgreSQL 17 database (using `imresamu/postgis` for multi-arch support).
*   **dawarich_sidekiq**: Background job processor.
*   **dawarich_redis**: Redis for Sidekiq and caching.
*   **dawarich_backup**: (Custom) A lightweight container that performs daily backups of the database to AWS S3.

## Prerequisites

*   Docker & Docker Compose
*   An AWS S3 Bucket (or S3-compatible storage)
*   AWS IAM User credentials with write access to the bucket.

## Setup

1.  **Clone the repository:**
    ```bash
    git clone <repository_url>
    cd dawarich
    ```

2.  **Configure Environment Variables:**
    Copy the example configuration (or edit the existing `.env`):
    ```bash
    cp .env.example .env # If you have an example, otherwise just edit .env
    nano .env
    ```

    **Crucial Settings for Backup:**
    Ensure these variables are set in your `.env` file:
    ```ini
    AWS_ACCESS_KEY_ID=your_access_key
    AWS_SECRET_ACCESS_KEY=your_secret_key
    AWS_REGION=your_region
    S3_BUCKET_NAME=your_backup_bucket_name
    BACKUP_SCHEDULE="0 3 * * *" # Cron expression (default: 3 AM daily)
    ```

3.  **Start the services:**
    ```bash
    docker compose up -d --build
    ```
    *Note: The `--build` flag is required the first time to build the backup container.*

## Backup & Restore

### Automatic Backups
Backups run automatically according to the `BACKUP_SCHEDULE` defined in `.env`.
Files are uploaded to your S3 bucket with the naming pattern: `dawarich_db_dump_YYYYMMDD_HHMMSS.sql.gz`.

### Manual Backup
To trigger an immediate backup manually:
```bash
docker exec dawarich_backup /usr/local/bin/backup.sh
```

### Restore
To restore from a backup:

1.  **Download the backup file** from S3 to your local machine (e.g., `backup.sql.gz`).
2.  **Copy the file** to the database container:
    ```bash
    docker cp backup.sql.gz dawarich_db:/tmp/backup.sql.gz
    ```
3.  **Execute the restore command:**
    *Warning: This will overwrite the existing database.*
    ```bash
    docker exec -it dawarich_db bash -c "gunzip -c /tmp/backup.sql.gz | psql -U postgres dawarich_development"
    ```

## Troubleshooting

*   **Architecture Issues (Mac/ARM64):**
    We use the `imresamu/postgis:17-3.5-alpine` image for the database to ensure compatibility with Apple Silicon (M1/M2/M3) and other ARM64 devices, as the official image may lack support.

*   **Backup Failures:**
    Check the logs of the backup container to see S3 upload errors or cron execution logs:
    ```bash
    docker logs dawarich_backup
    ```