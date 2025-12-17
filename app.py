import streamlit as st
from agent import run_agent

st.title("LLM + MCP Chatbot")

q = st.text_input("Ask a question:")
if st.button("Send") and q:
    with st.spinner("Thinking..."):
        ans = run_agent(q)
    st.write("Answer:", ans)
