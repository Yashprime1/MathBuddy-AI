# 🧮 MathBuddy AI

An intelligent multi-agent system that teaches children basic math through adaptive learning.

## 🌟 Features

- **Adaptive Difficulty**: Automatically adjusts based on student performance
- **Multi-Agent Architecture**: Coordinated AI agents working together
- **Personalized Learning**: Remembers each student's progress and style
- **Real-time Monitoring**: Proactive interventions when students struggle
- **Comprehensive Observability**: Logging, metrics, and tracing

## 🏗️ Architecture

### Multi-Agent System
- **Coordinator Agent**: Orchestrates the learning flow
- **Question Generator**: Creates adaptive math problems
- **Evaluator Agent**: Assesses answers with helpful feedback
- **Difficulty Adapter**: Adjusts challenge level dynamically
- **Encouragement Coach**: Provides motivational support
- **Progress Monitor**: Continuously monitors learning (loop agent)

### Key Technologies
- **Google Gemini API**: LLM-powered agents
- **FastAPI**: High-performance API
- **Streamlit**: Interactive web UI
- **Prometheus**: Metrics collection
- **OpenTelemetry**: Distributed tracing

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Google API Key ([Get one here](https://ai.google.dev/))

### Installation
```bash
# Clone the repository
git clone <your-repo-url>
cd mathbuddy-ai

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env and add your GOOGLE_API_KEY
```

### Running
```bash
# Interactive Demo (Recommended for first time)
python main.py --mode demo

# API Server
python main.py --mode api

# Web UI (requires API to be running)
python main.py --mode frontend

# Run Evaluations
python main.py --mode evaluate
```

### Using Docker
```bash
# Build and run all services
docker-compose up --build

# Access:
# - API: http://localhost:8000
# - Frontend: http://localhost:8501
# - Metrics: http://localhost:8000/metrics
```

## 📊 Key Concepts Demonstrated

| Concept | Implementation |
|---------|----------------|
| Sequential Agents | Coordinator → Evaluator → Adapter → Question |
| Parallel Agents | Encouragement + Difficulty run simultaneously |
| Loop Agent | Progress Monitor checks all sessions continuously |
| LLM Agents | Question Generator, Evaluator, Coach |
| Custom Tools | Math operations, visualizations |
| Session Management | In-memory session tracking |
| Long-term Memory | Student profiles and learning patterns |
| Observability | Structured logging, metrics, tracing |
| Agent Evaluation | Automated testing and benchmarking |
| A2A Protocol | Agents communicate via async methods |
| Deployment | Production-ready with Docker |

## 📖 API Documentation

Once the API is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Main Endpoints
```bash
# Start a learning session
POST /api/session/start
{
  "student_name": "Emma",
  "grade": 3
}

# Submit an answer
POST /api/session/answer
{
  "session_id": "uuid",
  "answer": "42"
}

# Get session status
GET /api/session/{session_id}

# Get student profile
GET /api/student/{student_name}
```

## 🧪 Testing
```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_agents.py

# Run with coverage
pytest --cov=agents --cov=tools --cov=memory
```

## 📈 Monitoring

### Metrics
Access Prometheus metrics at: http://localhost:8000/metrics

Key metrics:
- `agent_calls_total`: Total agent invocations
- `agent_duration_seconds`: Agent execution time
- `active_sessions`: Current active learning sessions
- `questions_answered_total`: Total questions answered

### Logs
Structured JSON logs are written to stdout. Use with log aggregators like:
- ELK Stack
- Splunk
- CloudWatch

## 🎯 Project Structure
```
mathbuddy-ai/
├── main.py                 # Main entry point
├── agents/                 # All AI agents
├── tools/                  # Custom tools
├── memory/                 # Session & long-term memory
├── observability/          # Logging, metrics, tracing
├── evaluation/             # Agent testing
├── api/                    # REST API server
├── frontend/               # Streamlit UI
└── tests/                  # Unit tests
```

## 🤝 Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Add tests for new features
4. Submit a pull request

## 📝 License

MIT License - see LICENSE file for details

## 👏 Acknowledgments

- Google Gemini API for powering the AI agents
- Open source community for amazing tools

---

Built with ❤️ for children learning math