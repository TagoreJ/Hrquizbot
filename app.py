import streamlit as st
import requests
import pandas as pd

# --- CONFIGURATION ---
st.set_page_config(page_title="HR Quiz Bot 2026", page_icon="🤖", layout="wide")

# Internal Google Apps Script URL for Leaderboard:
DEFAULT_SHEETS_API_URL = "https://script.google.com/macros/s/AKfycbxJjpFhJnVWvPvRJdLsXxQlqrq3oiwfnLjBd-OE6hwNtHMDZbbfQFpePs2pgdpocMWkMg/exec"
# Internal sheet URL provided by user for questions:
QUESTIONS_SHEET_CSV_URL = "https://docs.google.com/spreadsheets/d/1sDN18kw773EdrlHJNVRmFYl6rni1Y9yLmY74SE6w1AE/export?format=csv&gid=916012637"

# Fetch API key from Streamlit secrets (requires configuration on Streamlit Cloud)
try:
    OPENROUTER_API_KEY = st.secrets["OPENROUTER_API_KEY"]
except KeyError:
    st.error("Missing OpenRouter API Key. Please add `OPENROUTER_API_KEY` to your Streamlit secrets.")
    st.stop()
    
MODEL_NAME = "arcee-ai/trinity-large-preview:free"

# --- HELPER FUNCTIONS ---
@st.cache_data(ttl=3600)
def load_quiz_questions():
    try:
        # Fetch the CSV from the public Google Sheet
        df = pd.read_csv(QUESTIONS_SHEET_CSV_URL)
        # The columns (excluding Timestamp) are the questions
        questions = [col for col in df.columns if col.lower() != 'timestamp']
        return questions
    except Exception as e:
        return []

def get_chatbot_response(prompt, messages=None, system_prompt="You are a helpful HR expert and assistant. Provide concise answers."):
    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "HTTP-Referer": "https://streamlit.io/",
        "X-Title": "HR Quiz Bot",
        "Content-Type": "application/json"
    }
    api_messages = [{"role": "system", "content": system_prompt}]
    if messages:
        for msg in messages:
            api_messages.append({"role": msg["role"], "content": msg["content"]})
    
    api_messages.append({"role": "user", "content": prompt})
    data = {"model": MODEL_NAME, "messages": api_messages}
    
    try:
        response = requests.post(url, headers=headers, json=data)
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]
    except Exception as e:
        return f"Error communicating with AI: {e}"

def submit_score(name, score, url=DEFAULT_SHEETS_API_URL):
    data = {"name": name, "score": score}
    try:
        response = requests.post(url, json=data)
        response.raise_for_status()
        return "Score submitted successfully!"
    except Exception as e:
        return f"Failed to submit score: {e}"

def get_leaderboard(url=DEFAULT_SHEETS_API_URL):
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        if data.get("status") == "success":
            df = pd.DataFrame(data["data"])
            if not df.empty:
                df['score'] = pd.to_numeric(df['score'])
                try:
                     df['timestamp'] = pd.to_datetime(df['timestamp']).dt.strftime('%Y-%m-%d %H:%M')
                except Exception:
                     pass
            return df
        return pd.DataFrame([{"Error": data.get("message", "Unknown error")}])
    except Exception as e:
        return pd.DataFrame([{"Error": f"Failed to fetch data: {e}"}])

# --- MAIN APP LAYOUT ---
st.title("🤖 HR Trends 2026 Companion")

with st.sidebar:
    st.header("ℹ️ About")
    st.markdown("Test your HR knowledge and chat with our expert AI assistant!")
    st.markdown("---")

tab_assessment, tab_bot, tab_leaderboard = st.tabs(["📝 Interactive Assessment", "💬 Ask HR Bot", "🏆 Leaderboard"])

# Load dynamic questions from the provided sheet URL
quiz_questions = load_quiz_questions()

# --- INTERACTIVE QUIZ SECTION ---
with tab_assessment:
    st.header("Interactive HR Knowledge Assessment")
    st.markdown("Chat with our AI HR Expert to test your knowledge of 2026 HR Trends.")
    
    if not quiz_questions:
        st.warning("Could not load questions from the Google Sheet. Please check the sheet URL or connection.")
    else:
        # State Initialization
        if "quiz_state" not in st.session_state:
            st.session_state.quiz_state = 'intro'  # 'intro', 'asking', 'evaluating', 'finished'
            st.session_state.current_q_index = 0
            st.session_state.quiz_chat = []
            st.session_state.user_answers = []
            st.session_state.ai_evaluation = ""
            st.session_state.final_score = 0

        # Display Chat History
        for msg in st.session_state.quiz_chat:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
        
        if st.session_state.quiz_state == 'intro':
            if st.button("Start Assessment"):
                st.session_state.quiz_state = 'asking'
                st.session_state.current_q_index = 0
                st.session_state.quiz_chat = []
                st.session_state.user_answers = []
                
                # Ask first question
                first_q = quiz_questions[0]
                msg_text = f"**Welcome! Let's begin the assessment.**\n\n**Question 1/{len(quiz_questions)}:** {first_q}\n\n*Please type your answer below.*"
                st.session_state.quiz_chat.append({"role": "assistant", "content": msg_text})
                st.rerun()

        elif st.session_state.quiz_state == 'asking':
            if user_ans := st.chat_input("Type your answer here..."):
                # Save user answer
                st.session_state.quiz_chat.append({"role": "user", "content": user_ans})
                st.session_state.user_answers.append({
                    "question": quiz_questions[st.session_state.current_q_index],
                    "user_provided": user_ans
                })
                
                # Move to next question or finish
                st.session_state.current_q_index += 1
                if st.session_state.current_q_index < len(quiz_questions):
                    next_q = quiz_questions[st.session_state.current_q_index]
                    msg_text = f"**Question {st.session_state.current_q_index + 1}/{len(quiz_questions)}:** {next_q}"
                    st.session_state.quiz_chat.append({"role": "assistant", "content": msg_text})
                    st.rerun()
                else:
                    st.session_state.quiz_state = 'evaluating'
                    st.rerun()
                    
        elif st.session_state.quiz_state == 'evaluating':
            with st.chat_message("assistant"):
                st.markdown("*(Evaluating your answers... Please wait...)*")
                
                # Formulate final prompt
                transcript = ""
                for idx, ans_data in enumerate(st.session_state.user_answers):
                    transcript += f"Question {idx+1}: {ans_data['question']}\n"
                    transcript += f"Candidate's Answer: {ans_data['user_provided']}\n\n"
                
                system_prompt = "You are a friendly, encouraging HR professional assessing a candidate's knowledge of 2026 HR trends."
                prompt = (f"The user has completed the HR Assessment. Here are the questions and their answers:\n\n{transcript}\n"
                          f"First, critically evaluate their answers based on actual HR facts for the year 2026. "
                          f"Determine how many questions they answered reasonably correctly out of the {len(quiz_questions)} total questions. "
                          f"You MUST include the exact text 'FINAL_SCORE: X' in your response (where X is the integer number of correct answers).\n\n"
                          "Address the user directly. Tell them their score, warmly evaluate their correct and incorrect answers, "
                          "and provide a short, educational explanation for each topic like a helpful HR mentor.")
                
                ai_response = get_chatbot_response(prompt, system_prompt=system_prompt)
                
                # Extract score from AI response
                score = 0
                import re
                match = re.search(r'FINAL_SCORE:\s*(\d+)', ai_response)
                if match:
                    score = int(match.group(1))
                    
                ai_response_clean = re.sub(r'FINAL_SCORE:\s*\d+', '', ai_response).strip()
                
                st.session_state.final_score = score
                st.session_state.ai_evaluation = ai_response_clean
                st.session_state.quiz_chat.append({"role": "assistant", "content": ai_response_clean})
                st.session_state.quiz_state = 'finished'
                st.rerun()
                
        elif st.session_state.quiz_state == 'finished':
            st.success(f"You answered {st.session_state.final_score} out of {len(quiz_questions)} correctly!")
            
            with st.form("leaderboard_form"):
                st.write("Submit your AI-evaluated score to the leaderboard!")
                player_name = st.text_input("Enter your name:")
                submit_to_lb = st.form_submit_button("Submit Score")
                if submit_to_lb:
                    if player_name:
                        with st.spinner("Submitting score..."):
                            msg = submit_score(player_name, st.session_state.final_score, DEFAULT_SHEETS_API_URL)
                            if "successfully" in msg.lower(): st.success(msg)
                            else: st.error(msg)
                    else:
                        st.warning("Please enter a name.")
            
            if st.button("Retake Assessment"):
                st.session_state.quiz_state = 'intro'
                st.rerun()

# --- GENERAL CHATBOT SECTION ---
with tab_bot:
    st.header("Ask the HR Expert Bot")
    st.markdown("Have general questions about HR trends? Ask our AI assistant!")
    if "gen_messages" not in st.session_state:
        st.session_state.gen_messages = []
    for message in st.session_state.gen_messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    if prompt := st.chat_input("What is the most important HR trend for 2026? ", key="gen_chat"):
        st.chat_message("user").markdown(prompt)
        with st.chat_message("assistant"):
            message_placeholder = st.empty()
            message_placeholder.markdown("*(Thinking...)*")
            response = get_chatbot_response(prompt, st.session_state.gen_messages)
            message_placeholder.markdown(response)
        st.session_state.gen_messages.append({"role": "user", "content": prompt})
        st.session_state.gen_messages.append({"role": "assistant", "content": response})
    if st.button("Clear History"):
        st.session_state.gen_messages = []
        st.rerun()

# --- LEADERBOARD SECTION ---
with tab_leaderboard:
    st.header("🏆 Top Performers")
    if st.button("Refresh Leaderboard"):
        with st.spinner("Fetching data..."):
            df = get_leaderboard(DEFAULT_SHEETS_API_URL)
            if not df.empty and "Error" not in df.columns and "Message" not in df.columns:
                st.dataframe(df, use_container_width=True, hide_index=True)
            else:
                 if "Message" in df.columns: st.warning(df.iloc[0]["Message"])
                 else: st.dataframe(df, use_container_width=True, hide_index=True)
    else:
         st.info("Click 'Refresh' to load the latest scores.")
