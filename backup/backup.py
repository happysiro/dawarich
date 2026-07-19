#!/usr/bin/env python3
import os
import subprocess
import gzip
import boto3
from datetime import datetime
from typing import Any, Optional

def get_s3_client(role_arn: Optional[str], region: str) -> Any:
    """Returns an S3 client, assuming an IAM role if role_arn is specified."""
    if role_arn:
        print(f"[{datetime.now()}] Assuming IAM Role: {role_arn}...")
        sts_client = boto3.client("sts", region_name=region)
        assumed_role_object = sts_client.assume_role(
            RoleArn=role_arn,
            RoleSessionName="DawarichBackupSession"
        )
        credentials = assumed_role_object["Credentials"]
        return boto3.client(
            "s3",
            aws_access_key_id=credentials["AccessKeyId"],
            aws_secret_access_key=credentials["SecretAccessKey"],
            aws_session_token=credentials["SessionToken"],
            region_name=region
        )
    else:
        # Fall back to default SDK credentials resolution
        return boto3.client("s3", region_name=region)

def run_pg_dumpall(host: str, username: str, pgpassword: str) -> bytes:
    """Executes pg_dumpall command and returns the raw bytes stdout."""
    print(f"[{datetime.now()}] Dumping database from {host}...")
    env = os.environ.copy()
    env["PGPASSWORD"] = pgpassword
    
    cmd = [
        "pg_dumpall",
        "--clean",
        "--if-exists",
        f"--host={host}",
        f"--username={username}"
    ]
    
    result = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    return result.stdout

def main() -> None:
    print(f"[{datetime.now()}] Starting backup process...")
    
    s3_bucket = os.environ.get("S3_BUCKET_NAME")
    if not s3_bucket:
        print("Error: S3_BUCKET_NAME is not set.")
        exit(1)
        
    db_host = os.environ.get("DATABASE_HOST", "dawarich_db")
    db_user = os.environ.get("DATABASE_USERNAME", "postgres")
    db_pass = os.environ.get("PGPASSWORD", "password")
    
    role_arn = os.environ.get("AWS_ROLE_ARN")
    region = os.environ.get("AWS_REGION", "us-east-1")
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"dawarich_db_dump_{timestamp}.sql.gz"
    temp_file_path = f"/tmp/{filename}"
    
    try:
        raw_dump = run_pg_dumpall(db_host, db_user, db_pass)
        
        print(f"[{datetime.now()}] Compressing dump...")
        with gzip.open(temp_file_path, "wb") as f:
            f.write(raw_dump)
            
        s3_client = get_s3_client(role_arn, region)
        
        print(f"[{datetime.now()}] Uploading {filename} to S3 bucket {s3_bucket}...")
        s3_client.upload_file(temp_file_path, s3_bucket, filename)
        
        print(f"[{datetime.now()}] Backup completed and uploaded successfully to s3://{s3_bucket}/{filename}")
        
    except Exception as e:
        print(f"Error during backup process: {e}")
        raise e
    finally:
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)

if __name__ == "__main__":
    main()
