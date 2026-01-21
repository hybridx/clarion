#!/bin/bash
# Clarion Setup Script

set -e

echo "=== Clarion Setup ==="
echo ""

# Check for podman
if ! command -v podman &> /dev/null; then
    echo "Error: podman is not installed"
    echo "Please install podman: https://podman.io/getting-started/installation"
    exit 1
fi

# Check for podman-compose
if ! command -v podman-compose &> /dev/null; then
    echo "Error: podman-compose is not installed"
    echo "Install with: pip install podman-compose"
    exit 1
fi

echo "Starting containers..."
podman-compose up -d

echo ""
echo "Waiting for Ollama to be ready..."
sleep 5

# Wait for Ollama to be ready
MAX_ATTEMPTS=30
ATTEMPT=0
while ! podman exec clarion-ollama curl -s http://localhost:11434/api/tags > /dev/null 2>&1; do
    ATTEMPT=$((ATTEMPT + 1))
    if [ $ATTEMPT -ge $MAX_ATTEMPTS ]; then
        echo "Error: Ollama failed to start within timeout"
        exit 1
    fi
    echo "Waiting for Ollama... (attempt $ATTEMPT/$MAX_ATTEMPTS)"
    sleep 2
done

echo "Ollama is ready!"
echo ""

echo "Pulling LLM model (llama3.2)..."
podman exec clarion-ollama ollama pull llama3.2

echo ""
echo "Pulling embedding model (nomic-embed-text)..."
podman exec clarion-ollama ollama pull nomic-embed-text

echo ""
echo "=== Setup Complete ==="
echo ""
echo "Access Clarion:"
echo "  Frontend: http://localhost:3000"
echo "  API Docs: http://localhost:8000/docs"
echo ""
echo "To stop: podman-compose down"
echo "To view logs: podman-compose logs -f"

