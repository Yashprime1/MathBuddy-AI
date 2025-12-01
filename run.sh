## 🚀 **Running the System**

### **Setup**
# 1. Clone and setup
git clone https://github.com/your-username/mathbuddy-ai.git
cd mathbuddy-ai

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set environment variable
export GOOGLE_API_KEY="AIzaSyB7NDnLgU3FOF11KeX4bb7D0IwVBOhZLm0"

# 5. Run the API
python api/main.py

# 6. In another terminal, run the frontend
streamlit run frontend/app.py