#!/bin/sh
set -e

# Setup cron schedule (default: 3 AM daily)
SCHEDULE="${BACKUP_SCHEDULE:-0 3 * * *}"

echo "Setting up backup schedule: $SCHEDULE"
# Redirect output to Docker logs (stdout of PID 1)
echo "$SCHEDULE /usr/local/bin/backup.sh >> /proc/1/fd/1 2>&1" > /etc/crontabs/root

echo "Starting crond..."
exec crond -f -l 8
