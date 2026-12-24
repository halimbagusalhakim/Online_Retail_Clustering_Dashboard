import streamlit as st

from chatbot import ask, has_api_key
from components import page_title
from service_errors import SERVICE_ERRORS

AVATARS = {"user": ":material/person:", "assistant": ":material/chat:"}
EXAMPLES = [
    "What were net sales in France in 2011?",
    "Who are the top At-Risk customers in Germany?",
    "What sells well with the pink regency teacup?",
    "On which weekday do we sell the most?",
]
UNAVAILABLE = "The assistant is busy right now. Please wait a minute and ask again."
NO_API_KEY = "Add a Gemini API key to the `.env` file and restart the app to use the assistant."


def start_new_chat():
    st.session_state.chat = []


def show_message(message):
    with st.chat_message(message["role"], avatar=AVATARS[message["role"]]):
        st.markdown(message["text"])
        if message.get("queries"):
            st.caption("Calculated with a query written by AI. Check it before you rely on the numbers.")
            with st.expander("Show query"):
                for query in message["queries"]:
                    st.code(query, language="sql", wrap_lines=True)


def answer_question(question):
    if not has_api_key():
        return {"role": "assistant", "text": NO_API_KEY, "failed": True}
    history = [(message["role"], message["text"]) for message in chat if not message.get("failed")]
    try:
        reply = ask(question, history)
    except SERVICE_ERRORS:
        return {"role": "assistant", "text": UNAVAILABLE, "failed": True}
    return {"role": "assistant", "text": reply["answer"], "queries": reply["queries"]}


chat = st.session_state.setdefault("chat", [])
question = st.chat_input("Ask a question about the shop")

with st.container(key="assistant"):
    title_column, button_column = st.columns([4, 1], vertical_alignment="center")
    with title_column:
        page_title("Data assistant")
    button_column.button(
        "New chat", icon=":material/add:", on_click=start_new_chat, disabled=not chat, width="stretch"
    )

    examples = st.empty()
    if not chat and not question:
        with examples.container(key="examples"):
            for row in (EXAMPLES[:2], EXAMPLES[2:]):
                for column, example in zip(st.columns(2), row):
                    if column.button(example, width="stretch"):
                        question = example

    for message in chat:
        show_message(message)

    if question:
        examples.empty()
        asked = {"role": "user", "text": question}
        show_message(asked)
        with st.spinner("Looking up the data"):
            reply = answer_question(question)
        chat.extend([asked | {"failed": reply.get("failed", False)}, reply])
        st.rerun()
