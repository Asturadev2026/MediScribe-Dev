FROM python:3.10-slim

WORKDIR /app

# Install system dependencies needed for audio processing and ML compilation
RUN apt-get update && apt-get install -y gcc g++ ffmpeg && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Create a non-root user (Hugging Face Spaces requirement)
RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH \
    PYTHONPATH=/home/user/app/backend

WORKDIR $HOME/app

# Copy application code with proper ownership
COPY --chown=user . $HOME/app

# Hugging Face exposes port 7860 by default
EXPOSE 7860

# Start the FastAPI backend
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "7860"]
