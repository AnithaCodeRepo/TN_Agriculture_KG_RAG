
import streamlit as st
from rag_pipeline import generate_answer

# Page configuration
st.set_page_config(
    page_title="Tamil Nadu Agriculture Scheme Assistant",
    page_icon="🌾",
    layout="centered"
)

# Application heading
st.title("🌾 Tamil Nadu Agriculture Scheme Assistant")

st.write(
    "Ask questions about Tamil Nadu Government "
    "Agriculture and Farmers Welfare Schemes."
)

st.caption(
    "Powered by Knowledge Graph RAG | Neo4j | OpenAI"
)

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display previous messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Accept user question
question = st.chat_input(
    "Ask about agriculture schemes..."
)

if question:

    # Display user question
    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):
        st.markdown(question)

    # Generate answer
    with st.chat_message("assistant"):

        with st.spinner(
            "Searching government schemes..."
        ):
            try:
                answer = generate_answer(question)
                st.markdown(answer)

            except Exception as e:
                answer = (
                    "Sorry, something went wrong while "
                    "processing your question."
                )
                st.error(answer)
                st.exception(e)

    # Save assistant response
    st.session_state.messages.append({
        "role": "assistant",
        "content": answer
    })
