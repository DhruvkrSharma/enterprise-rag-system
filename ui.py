import streamlit as st
import requests
import time

API_URL = "http://localhost:8000"

st.set_page_config(page_title="Enterprise RAG Assistant", page_icon="🔒", layout="wide")

# Initialize session state
if "token" not in st.session_state:
    st.session_state.token = None
    st.session_state.username = None
    st.session_state.role = None
    st.session_state.messages = []

st.title("🔒 Enterprise RAG Intelligence System")
st.markdown("Secure, context-aware retrieval with strict **Role-Based Access Control (RBAC)**.")

# --- Sidebar Authentication ---
with st.sidebar:
    st.header("Authentication")
    st.markdown("Simulate different employee roles to test access control.")
    
    users = {
        "alice (Employee - General)": "alice",
        "bob (HR)": "bob",
        "carol (Manager)": "carol",
        "dave (Security Analyst)": "dave",
        "eve (Compliance Officer)": "eve",
        "frank (Admin)": "frank"
    }
    
    selected_user_label = st.selectbox("Select User", list(users.keys()))
    selected_username = users[selected_user_label]
    
    if st.button("Login"):
        try:
            response = requests.post(f"{API_URL}/auth/login", json={"username": selected_username})
            if response.status_code == 200:
                data = response.json()
                st.session_state.token = data["token"]
                st.session_state.username = selected_username
                st.session_state.role = data["role"]
                st.session_state.messages = []  # Clear chat on new login
                st.success(f"Logged in as **{selected_username}**")
            else:
                st.error("Login failed.")
        except requests.exceptions.ConnectionError:
            st.error("Cannot connect to FastAPI backend. Is it running?")

    if st.session_state.username:
        st.info(f"**Current User:** {st.session_state.username}\n\n**Role:** {st.session_state.role}")
        
        st.markdown("---")
        st.markdown("**Test Queries:**")
        
        # Helper buttons for quick testing
        if st.button("What is the PTO policy?"):
            st.session_state.test_query = "What is the PTO policy?"
        if st.button("Show failed logins from foreign IPs"):
            st.session_state.test_query = "Show me failed login attempts from foreign IP addresses"
        if st.button("Q4 Audit findings"):
            st.session_state.test_query = "What were the critical audit findings in Q4 2024?"
        if st.button("What monitoring stack is used?"):
            st.session_state.test_query = "What monitoring stack does the platform use?"

# --- Main Chat Interface ---
if not st.session_state.token:
    st.warning("Please login from the sidebar to start chatting.")
else:
    # Display chat history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant" and "metadata" in msg:
                with st.expander("View Retrieval & RBAC Details"):
                    st.json(msg["metadata"])

    # Chat input
    prompt = st.chat_input("Ask a question about enterprise data...")
    
    # Handle pre-filled test query from sidebar
    if "test_query" in st.session_state:
        prompt = st.session_state.test_query
        del st.session_state.test_query

    if prompt:
        # Display user message
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # Call FastAPI backend
        with st.chat_message("assistant"):
            with st.spinner("Processing query... (Authenticating ➔ Routing ➔ Retrieving ➔ Filtering ➔ Generating)"):
                try:
                    payload = {"username": st.session_state.username, "question": prompt}
                    res = requests.post(f"{API_URL}/query", json=payload)
                    
                    if res.status_code == 200:
                        data = res.json()
                        answer = data["answer"]
                        
                        # Append citations
                        if data.get("citations"):
                            answer += "\n\n**Sources:**\n"
                            for i, cite in enumerate(data["citations"]):
                                answer += f"- [{i+1}] `{cite['source']}` *(Score: {cite['relevance_score']:.2f})*\n"
                        
                        st.markdown(answer)
                        
                        # Prepare metadata
                        metadata = {
                            "Category": data.get("query_category"),
                            "Access Decision": "Granted" if data.get("access_decision", {}).get("authorized") else "Denied",
                            "Overall Confidence": data.get("confidence"),
                            "Processing Time": f"{data.get('processing_time_ms')} ms",
                            "Retrieval Trace": data.get("trace")
                        }
                        
                        with st.expander("View Retrieval & RBAC Details"):
                            st.json(metadata)
                            
                        st.session_state.messages.append({
                            "role": "assistant", 
                            "content": answer,
                            "metadata": metadata
                        })
                        
                    elif res.status_code == 403:
                        msg = f"**Access Denied (403):** {res.json().get('detail', 'Unauthorized')}"
                        st.error(msg)
                        st.session_state.messages.append({"role": "assistant", "content": msg})
                    else:
                        st.error(f"Backend Error: {res.text}")
                except requests.exceptions.ConnectionError:
                    st.error("Cannot connect to backend. Ensure `python main.py` is running.")
