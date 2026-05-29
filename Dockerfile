FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY bot/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application
COPY . .

# Expose port
EXPOSE 8000

# Set environment variable for PYTHONPATH
ENV PYTHONPATH=/app/bot

# Run the application
CMD ["uvicorn", "bot.main:app", "--host", "0.0.0.0", "--port", "8000"]
