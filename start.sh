#!/bin/bash

# Configuration
PORT=8000
HOST="0.0.0.0"

echo "🚀 Starting OpenClaw LogViewer..."

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed."
    exit 1
fi

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate venv
source venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install -r requirements.txt > /dev/null

# Check specific log paths if needed, or warn
# (The app handles fallbacks, but we can inform the user)

echo "✅ Ready!"
echo "📡 Server running at http://localhost:$PORT"
echo "   (Press Ctrl+C to stop)"

# Start Server
uvicorn main:app --host $HOST --port $PORT --reload
