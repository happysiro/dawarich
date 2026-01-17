#!/bin/sh
set -e

echo "[$(date)] Starting backup..."

# Check environment variables
if [ -z "$S3_BUCKET_NAME" ]; then
  echo "Error: S3_BUCKET_NAME is not set."
  exit 1
fi

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
FILENAME="dawarich_db_dump_${TIMESTAMP}.sql.gz"
TEMP_FILE="/tmp/${FILENAME}"

# Dump and compress
# PGPASSWORD is expected to be set in the environment
echo "[$(date)] Dumping database from ${DATABASE_HOST:-dawarich_db}..."
pg_dumpall --clean --if-exists --host="${DATABASE_HOST:-dawarich_db}" --username="${DATABASE_USERNAME:-postgres}" | gzip > "$TEMP_FILE"

echo "[$(date)] Backup created at $TEMP_FILE. Uploading to S3..."

# Upload to S3
aws s3 cp "$TEMP_FILE" "s3://${S3_BUCKET_NAME}/${FILENAME}"

# Remove temp file
rm "$TEMP_FILE"

echo "[$(date)] Backup completed and uploaded to s3://${S3_BUCKET_NAME}/${FILENAME}"
