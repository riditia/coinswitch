# Dockerfile
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1
WORKDIR /app

# system deps (add any broker libs / OS deps you need)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential git curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements & install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy code
COPY . .

# Create logs directory inside container
RUN mkdir -p /var/log/tradingapp && chown -R root:root /var/log/tradingapp

EXPOSE 8080

# Use run.py (which you already have). Cloud/VM will bind container to port 8080
CMD ["python", "run.py"]