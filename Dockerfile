FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    ffmpeg \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements first (cache layer)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy bot files
COPY bot.py .

# Environment variables (isi di docker run atau .env)
ENV API_ID=""
ENV API_HASH=""
ENV BOT_TOKEN=""
ENV OWNER_IDS=""
ENV BOT_NAME="Erlandi Server"

# Run bot
CMD ["python3", "-u", "bot.py"]
