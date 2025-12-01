"""
Streamlit Frontend for MathBuddy AI
"""

import streamlit as st
import requests
import time
import os
from datetime import datetime

# API base URL - use environment variable if set (for Docker), otherwise default to localhost
API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(
    page_title="MathBuddy AI",
    page_icon="🧮",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
.big-font {
    font-size:50px !important;
    font-weight: bold;
}
.question-box {
    background-color: #f0f2f6;
    padding: 30px;
    border-radius: 10px;
    font-size: 24px;
    text-align: center;
    margin: 20px 0;
}
.correct {
    color: green;
    font-size: 20px;
}
.incorrect {
    color: red;
    font-size: 20px;
}
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'session_id' not in st.session_state:
    st.session_state.session_id = None
if 'current_question' not in st.session_state:
    st.session_state.current_question = None
if 'stats' not in st.session_state:
    st.session_state.stats = {"score": 0, "streak": 0, "level": 1}

# Title
st.markdown('<p class="big-font">🧮 MathBuddy AI</p>', unsafe_allow_html=True)
st.markdown("### Your Personal Math Learning Companion!")

# API Health Check
try:
    health_response = requests.get(f"{API_URL}/health", timeout=2)
    if health_response.status_code == 200:
        st.success("✅ API Server Connected")
    else:
        st.warning("⚠️ API Server Status Unknown")
except requests.exceptions.ConnectionError:
    st.error("❌ API Server Not Running - Please start it with: `python main.py --mode api`")
except Exception:
    pass  # Silently ignore other errors for health check

# Sidebar
with st.sidebar:
    st.header("📊 Your Progress")
    
    if st.session_state.session_id:
        st.metric("Score", st.session_state.stats["score"])
        st.metric("Streak 🔥", st.session_state.stats["streak"])
        st.metric("Level", st.session_state.stats["level"])
        
        if st.button("End Session"):
            try:
                requests.post(f"{API_URL}/api/session/{st.session_state.session_id}/end", timeout=5)
            except requests.exceptions.ConnectionError:
                st.warning("Could not connect to API server, but session ended locally.")
            except Exception as e:
                st.warning(f"Error ending session on server: {str(e)}")
            finally:
                st.session_state.session_id = None
                st.success("Session ended! Great work! 🎉")
                st.rerun()
    else:
        st.info("Start a session to see your progress!")

# Main content
if not st.session_state.session_id:
    # Start screen
    st.write("## Let's Start Learning! 🚀")
    
    col1, col2 = st.columns(2)
    
    with col1:
        student_name = st.text_input("What's your name?", placeholder="Enter your name")
    
    with col2:
        grade = st.selectbox("What grade are you in?", [1, 2, 3, 4, 5])
    
    if st.button("Start Learning!", type="primary"):
        if student_name:
            try:
                # Start session
                response = requests.post(
                    f"{API_URL}/api/session/start",
                    json={"student_name": student_name, "grade": grade},
                    timeout=5
                )
                
                if response.status_code == 200:
                    data = response.json()
                    st.session_state.session_id = data["session_id"]
                    st.session_state.current_question = data["question"]
                    st.session_state.stats = {
                        "score": 0,
                        "streak": 0,
                        "level": data["level"]
                    }
                    st.success(data["message"])
                    st.rerun()
                else:
                    st.error(f"Error starting session: {response.status_code} - {response.text}")
            except requests.exceptions.ConnectionError:
                st.error("""
                **⚠️ API Server Not Running**
                
                The backend API server is not running. Please start it first:
                
                1. Open a terminal
                2. Navigate to the project directory
                3. Run: `python main.py --mode api`
                
                Or use: `uvicorn api.api:app --reload --port 8000`
                
                Once the API server is running on port 8000, refresh this page and try again.
                """)
            except requests.exceptions.Timeout:
                st.error("The API server took too long to respond. Please check if it's running.")
            except Exception as e:
                st.error(f"An error occurred: {str(e)}")
        else:
            st.warning("Please enter your name!")

else:
    # Learning screen
    st.write(f"## Question Time! 🤔")
    
    if st.session_state.current_question:
        # Display question
        st.markdown(
            f'<div class="question-box">{st.session_state.current_question["question"]}</div>',
            unsafe_allow_html=True
        )
        
        # Answer input
        answer = st.text_input("Your answer:", key="answer_input")
        
        col1, col2, col3 = st.columns([1, 1, 2])
        
        with col1:
            submit_button = st.button("Submit ✓", type="primary")
        
        with col2:
            skip_button = st.button("Skip ⏭️")
        
        if submit_button and answer:
            try:
                # Submit answer
                response = requests.post(
                    f"{API_URL}/api/session/answer",
                    json={
                        "session_id": st.session_state.session_id,
                        "answer": answer
                    },
                    timeout=5
                )
                
                if response.status_code == 200:
                    data = response.json()
                    
                    # Show feedback
                    if data["is_correct"]:
                        st.markdown(f'<p class="correct">✅ {data["encouragement"]}</p>', unsafe_allow_html=True)
                        st.balloons()
                    else:
                        st.markdown(f'<p class="incorrect">❌ {data["explanation"]}</p>', unsafe_allow_html=True)
                        st.markdown(f'<p class="incorrect">💡 {data["encouragement"]}</p>', unsafe_allow_html=True)
                    
                    # Update stats
                    st.session_state.stats = {
                        "score": data["score"],
                        "streak": data["streak"],
                        "level": data["level"]
                    }
                    
                    # Update question
                    st.session_state.current_question = data["next_question"]
                    
                    time.sleep(2)
                    st.rerun()
                else:
                    st.error(f"Error submitting answer: {response.status_code} - {response.text}")
            except requests.exceptions.ConnectionError:
                st.error("""
                **⚠️ Lost Connection to API Server**
                
                The backend API server appears to have stopped. Please:
                
                1. Make sure the API server is running: `python main.py --mode api`
                2. Refresh this page and try again
                """)
            except requests.exceptions.Timeout:
                st.error("The API server took too long to respond. Please try again.")
            except Exception as e:
                st.error(f"An error occurred: {str(e)}")