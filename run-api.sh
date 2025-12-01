#!/bin/bash
# Helper script to run the API server with virtual environment

cd "$(dirname "$0")"

# Activate virtual environment
source venv/bin/activate

# Check if API key is set
if [ -z "$GOOGLE_API_KEY" ]; then
    echo "⚠️  Warning: GOOGLE_API_KEY environment variable is not set!"
    echo "Please set it with: export GOOGLE_API_KEY='your-key-here'"
    echo ""
fi

# Run the API server
echo "🚀 Starting MathBuddy AI API Server..."
echo "📍 API will be available at: http://localhost:8000"
echo "📚 API Documentation: http://localhost:8000/docs"
echo "📊 Metrics: http://localhost:8000/metrics"
echo ""
python main.py --mode api

