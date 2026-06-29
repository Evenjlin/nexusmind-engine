# Use a lightweight, optimized Python base image
FROM python:3.11-slim

# Prevent Python from writing .pyc files to disk and ensure logs dump instantly
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Set up an isolated system workspace directory
WORKDIR /app

# Install system utilities needed for compiling certain dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy only requirements first to optimize Docker cache layers
COPY requirements.txt .

# Install dependencies cleanly
RUN pip install --no-cache-dir -r requirements.txt

# Copy the entire application matrix into the container
COPY . .

# Ensure the local workspace directory exists inside the cluster container
RUN mkdir -p workspace_history

# Expose Streamlit's default network port
EXPOSE 8501

# Run healthcheck validation to ensure service stability
HEALTHCHECK CMD curl --fail http://localhost:8501/_stcore/health || exit 1

# Launch the interactive microservice engine
CMD ["python", "-m", "streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]