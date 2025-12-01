"""
MathBuddy AI - Main Entry Point
================================
Multi-Agent Adaptive Math Learning System for Children

This is the main orchestrator that demonstrates all key concepts:
1. Multi-agent system (Sequential, Parallel, Loop)
2. Custom tools
3. Session & Memory management
4. Context engineering
5. Observability (Logging, Tracing, Metrics)
6. Agent evaluation
7. A2A Protocol
8. Deployment ready

Usage:
    python main.py --mode api          # Run API server
    python main.py --mode frontend     # Run Streamlit UI
    python main.py --mode demo         # Run interactive demo
    python main.py --mode evaluate     # Run agent evaluation
"""

import asyncio
import argparse
import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from observability.logging_config import configure_logging
import structlog

# Configure logging first
configure_logging()
logger = structlog.get_logger()


def check_environment():
    """Check if required environment variables are set"""
    api_key = os.getenv('GOOGLE_API_KEY')
    
    if not api_key:
        logger.error("GOOGLE_API_KEY not set")
        print("\n❌ Error: GOOGLE_API_KEY environment variable not set!")
        print("\nPlease set it using:")
        print("  export GOOGLE_API_KEY='your-api-key-here'")
        print("\nOr create a .env file with:")
        print("  GOOGLE_API_KEY=your-api-key-here")
        sys.exit(1)
    
    logger.info("environment_check_passed", api_key_present=True)


async def run_demo():
    """
    Run an interactive demo session.
    Demonstrates the complete learning flow with all agents.
    """
    from google import genai
    from agents.coordinator import CoordinatorAgent
    from agents.progress_monitor import ProgressMonitorAgent
    from memory.session_manager import SessionManager
    from memory.memory_bank import MemoryBank
    
    logger.info("demo_mode_starting")
    
    print("\n" + "="*60)
    print("🧮 MathBuddy AI - Interactive Demo")
    print("="*60 + "\n")
    
    # Initialize components
    print("Initializing AI agents...")
    session_manager = SessionManager()
    memory_bank = MemoryBank()
    client = genai.Client(api_key=os.getenv('GOOGLE_API_KEY'))
    coordinator = CoordinatorAgent(session_manager, memory_bank)
    progress_monitor = ProgressMonitorAgent(session_manager, memory_bank)
    
    # Start progress monitor in background
    monitor_task = asyncio.create_task(progress_monitor.start_monitoring())
    
    print("✓ Agents initialized!\n")
    
    # Get student info
    student_name = input("👋 What's your name? ")
    grade = int(input("📚 What grade are you in? (1-5): "))
    
    print(f"\nGreat! Let's start learning, {student_name}! 🚀\n")
    
    # Start session
    session_result = await coordinator.start_learning_session(
        student_name=student_name,
        grade=grade
    )
    
    print(f"✨ {session_result['message']}")
    print(f"📊 Starting at Level {session_result['level']}\n")
    
    session_id = session_result['session_id']
    question_count = 0
    max_questions = 10
    
    # Learning loop
    while question_count < max_questions:
        question_count += 1
        
        # Get session status
        session = await session_manager.get_session(session_id)
        
        print(f"\n{'='*60}")
        print(f"Question {question_count}/{max_questions} | Level {session.level} | Score: {session.score} | Streak: {session.streak}🔥")
        print(f"{'='*60}\n")
        
        # Display question
        current_q = session.current_question
        print(f"❓ {current_q['question']}")
        
        # Get answer
        answer = input("\n💡 Your answer: ")
        
        if answer.lower() == 'quit':
            print("\n👋 Thanks for practicing!")
            break
        
        # Process answer
        print("\n🤖 Agents are evaluating your answer...")
        result = await coordinator.process_answer(
            session_id=session_id,
            answer=answer
        )
        
        # Show feedback
        if result['is_correct']:
            print(f"\n✅ Correct! {result['encouragement']}")
        else:
            print(f"\n❌ Not quite right.")
            print(f"📖 {result['explanation']}")
            print(f"💪 {result['encouragement']}")
        
        # Show level changes
        if result['level'] > session.level:
            print(f"\n🎉 LEVEL UP! You're now at Level {result['level']}!")
        elif result['level'] < session.level:
            print(f"\n📉 Let's practice more at Level {result['level']}")
        
        await asyncio.sleep(1)
    
    # End session
    await session_manager.end_session(session_id)
    progress_monitor.stop_monitoring()
    
    # Show final stats
    final_session = await session_manager.get_session(session_id)
    print(f"\n{'='*60}")
    print("📊 Session Summary")
    print(f"{'='*60}")
    print(f"Total Questions: {final_session.total_questions}")
    print(f"Correct Answers: {final_session.correct_answers}")
    print(f"Accuracy: {final_session.accuracy * 100:.1f}%")
    print(f"Final Score: {final_session.score}")
    print(f"Final Level: {final_session.level}")
    print(f"{'='*60}\n")
    
    print(f"🌟 Great job, {student_name}! Keep practicing!\n")
    
    logger.info("demo_completed", 
                student=student_name,
                questions=final_session.total_questions,
                accuracy=final_session.accuracy)


async def run_evaluation():
    """
    Run comprehensive agent evaluation.
    Tests all agents and generates performance report.
    """
    from google import genai
    from agents.coordinator import CoordinatorAgent
    from agents.question_generator import QuestionGeneratorAgent
    from agents.evaluator import EvaluatorAgent
    from memory.session_manager import SessionManager
    from memory.memory_bank import MemoryBank
    from evaluation.agent_evaluator import AgentEvaluator
    
    logger.info("evaluation_mode_starting")
    
    print("\n" + "="*60)
    print("🔬 MathBuddy AI - Agent Evaluation")
    print("="*60 + "\n")
    
    # Initialize components
    session_manager = SessionManager()
    memory_bank = MemoryBank()
    client = genai.Client(api_key=os.getenv('GOOGLE_API_KEY'))
    
    coordinator = CoordinatorAgent(session_manager, memory_bank)
    question_gen = QuestionGeneratorAgent(client)
    evaluator = EvaluatorAgent(client)
    
    evaluator_system = AgentEvaluator()
    
    print("Running evaluations...\n")
    
    # Test 1: Question Quality
    print("1️⃣ Testing Question Generator Quality...")
    quality_results = await evaluator_system.evaluate_question_quality(question_gen)
    print(f"   ✓ Progression Score: {quality_results['progression_score']:.2%}")
    print(f"   ✓ Variety Score: {quality_results['variety_score']:.2%}")
    print(f"   ✓ Overall Quality: {quality_results['overall_quality']:.2%}\n")
    
    # Test 2: Evaluator Accuracy
    print("2️⃣ Testing Evaluator Accuracy...")
    accuracy_results = await evaluator_system.evaluate_evaluator_accuracy(evaluator)
    print(f"   ✓ Test Cases: {accuracy_results['test_cases']}")
    print(f"   ✓ Accuracy: {accuracy_results['accuracy']:.2%}\n")
    
    # Test 3: System Performance
    print("3️⃣ Benchmarking System Performance...")
    benchmark_results = await evaluator_system.benchmark_agent_performance(coordinator, num_sessions=5)
    print(f"   ✓ Success Rate: {benchmark_results['success_rate']:.2%}")
    print(f"   ✓ Avg Response Time: {benchmark_results['avg_response_time']:.2f}s")
    print(f"   ✓ Median Response Time: {benchmark_results['median_response_time']:.2f}s\n")
    
    # Summary
    print("="*60)
    print("📋 Evaluation Summary")
    print("="*60)
    
    overall_score = (
        quality_results['overall_quality'] * 0.3 +
        accuracy_results['accuracy'] * 0.4 +
        benchmark_results['success_rate'] * 0.3
    )
    
    print(f"\n🎯 Overall System Score: {overall_score:.2%}\n")
    
    if overall_score >= 0.9:
        print("✅ EXCELLENT - System performing at high level!")
    elif overall_score >= 0.75:
        print("✓ GOOD - System performing well!")
    else:
        print("⚠️  NEEDS IMPROVEMENT - Review agent implementations")
    
    print()
    
    logger.info("evaluation_completed", overall_score=overall_score)


def run_api():
    """Run the FastAPI server"""
    import uvicorn
    from api.api import app
    
    logger.info("api_mode_starting")
    
    print("\n" + "="*60)
    print("🚀 Starting MathBuddy AI API Server")
    print("="*60)
    print("\nAPI Documentation: http://localhost:8000/docs")
    print("Metrics: http://localhost:8000/metrics")
    print("Health: http://localhost:8000/health\n")
    
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")


def run_frontend():
    """Run the Streamlit frontend"""
    import subprocess
    
    logger.info("frontend_mode_starting")
    
    print("\n" + "="*60)
    print("🎨 Starting MathBuddy AI Frontend")
    print("="*60)
    print("\nOpening in browser: http://localhost:8501\n")
    
    subprocess.run([
        "streamlit", "run",
        "frontend/app.py",
        "--server.port=8501"
    ])


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="MathBuddy AI - Adaptive Math Learning System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --mode demo         # Run interactive demo
  python main.py --mode api          # Start API server
  python main.py --mode frontend     # Start web UI
  python main.py --mode evaluate     # Run evaluations
        """
    )
    
    parser.add_argument(
        '--mode',
        choices=['demo', 'api', 'frontend', 'evaluate'],
        default='demo',
        help='Run mode (default: demo)'
    )
    
    args = parser.parse_args()
    
    # Check environment
    check_environment()
    
    # Route to appropriate mode
    if args.mode == 'demo':
        asyncio.run(run_demo())
    elif args.mode == 'api':
        run_api()
    elif args.mode == 'frontend':
        run_frontend()
    elif args.mode == 'evaluate':
        asyncio.run(run_evaluation())


if __name__ == "__main__":
    main()