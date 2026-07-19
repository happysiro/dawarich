FROM postgres:17-alpine

# Install Python 3, pip, and required packages
RUN apk add --no-cache python3 py3-pip && \
    python3 -m venv /opt/venv && \
    /opt/venv/bin/pip install --no-cache-dir boto3 croniter

ENV PATH="/opt/venv/bin:$PATH"

COPY backup.py /usr/local/bin/backup.py
COPY entrypoint.py /usr/local/bin/entrypoint.py

RUN chmod +x /usr/local/bin/backup.py /usr/local/bin/entrypoint.py

ENTRYPOINT ["python3", "/usr/local/bin/entrypoint.py"]
