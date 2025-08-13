# Generic Dockerfile for pipeline images
# This Dockerfile builds an image containing all pipeline configurations and scripts

# Use Python 3.9 slim image as base
FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    wget \
    git \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
RUN pip install --no-cache-dir \
    pyyaml \
    requests \
    pandas \
    sqlalchemy \
    psycopg2-binary \
    pymongo \
    redis \
    boto3 \
    azure-storage-blob \
    google-cloud-storage

# Copy the entire pipeline directory structure
COPY . /app/

# Make scripts executable
RUN find /app -name "*.py" -exec chmod +x {} \;

# Set environment variables
ENV PYTHONPATH=/app
ENV PIPELINE_HOME=/app

# Create a default entrypoint script
RUN echo '#!/bin/bash\n\
echo "Pipeline container started"\n\
echo "Available pipelines:"\n\
ls -la /app/\n\
echo ""\n\
echo "To run a specific pipeline script:"\n\
echo "python /app/pipeline_name/script.py"\n\
echo ""\n\
echo "Container is ready for use"\n\
exec "$@"' > /app/entrypoint.sh && chmod +x /app/entrypoint.sh

# Set the entrypoint
ENTRYPOINT ["/app/entrypoint.sh"]

# Default command
CMD ["bash"] 