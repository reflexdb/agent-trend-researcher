FROM python:3.12-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy agent source
COPY trend_researcher/ ./trend_researcher/
COPY scheduler/ ./scheduler/

# Environment variables must be passed at runtime via --env-file or -e flags.
# Never bake secrets into the image.

CMD ["python", "scheduler/run_weekly.py", "--time", "08:00"]
