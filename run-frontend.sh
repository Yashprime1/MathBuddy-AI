#!/bin/bash
# Helper script to run the frontend with virtual environment

cd "$(dirname "$0")"

# Activate virtual environment
source venv/bin/activate

# Check if API key is set
if [ -z "$GOOGLE_API_KEY" ]; then
    echo "⚠️  Warning: GOOGLE_API_KEY environment variable is not set!"
    echo "Please set it with: export GOOGLE_API_KEY='your-key-here'"
    echo ""
fi

# Run the frontend
echo "🎨 Starting MathBuddy AI Frontend..."
echo "🌐 Frontend will be available at: http://localhost:8501"
echo ""
echo "⚠️  Make sure the API server is running first!"
echo "   Run: ./run-api.sh or python main.py --mode api"
echo ""
python main.py --mode frontend

