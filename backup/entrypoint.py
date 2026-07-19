#!/usr/bin/env python3
import os
import time
import subprocess
from datetime import datetime
from croniter import croniter
from typing import NoReturn

def run_backup() -> None:
    """Invokes the backup.py script."""
    print(f"[{datetime.now()}] Triggering backup script...")
    # Invoke backup.py script
    subprocess.run(["python3", "/usr/local/bin/backup.py"], check=True)

def main() -> NoReturn:
    schedule_expr = os.environ.get("BACKUP_SCHEDULE", "0 3 * * *")
    print(f"Setting up backup schedule: {schedule_expr}")
    
    while True:
        now = datetime.now()
        cron = croniter(schedule_expr, now)
        next_run = cron.get_next(datetime)
        sleep_seconds = (next_run - now).total_seconds()
        
        print(f"Next backup scheduled at {next_run} (in {sleep_seconds:.1f} seconds)")
        if sleep_seconds > 0:
            time.sleep(sleep_seconds)
            
        try:
            run_backup()
        except Exception as e:
            print(f"Backup failed: {e}")
            # We don't crash the entrypoint loop, so the next schedule can still be triggered.

if __name__ == "__main__":
    main()
