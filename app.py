import re

import streamlit as st

import config
from pipeline import Chatbot

st.set_page_config(page_title="AuroraCommerce Assistant")


@st.cache_resource
def load_bot():
    bot = Chatbot()
    if not bot.store.docs and config.SEED_DIR.exists():
        bot.store.add_folder(config.SEED_DIR)
    return bot


def safe_markdown(text):
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    return text.replace("$", "\\$")


def show(result):
    st.caption(f"Route: **{result['route'] or 'ERROR'}** | {result['latency_s']}s")
    if result["blocked"] or result["route"] == "REFUSE_OR_CLARIFY":
        st.warning(safe_markdown(result["answer"]))
    else:
        st.markdown(safe_markdown(result["answer"]))

    if result["citations"]:
        st.markdown("**Sources**")
        for c in result["citations"]:
            st.text(f"{c['filename']}  >  {c['section']}  (score {c['score']})")

    if result["sql"]:
        with st.expander(f"SQL ({result['row_count']} rows)"):
            st.code(result["sql"], language="sql")
            if result["rows"]:
                st.dataframe(result["rows"][:20])

    if result["error"]:
        with st.expander("Error details"):
            st.text(result["error"])


bot = load_bot()
st.title("AuroraCommerce Assistant")

if not config.DB_PATH.exists():
    st.error(f"Database not found at {config.DB_PATH}. Copy seed_data/ into the project folder.")
    st.stop()

with st.sidebar:
    st.header("Documents")
    files = st.file_uploader("Upload PDF, TXT or MD", type=["pdf", "txt", "md"], accept_multiple_files=True)
    if files and st.button("Index files"):
        for f in files:
            st.write(bot.store.add(f.name, f.getvalue()))
    for name, doc in bot.store.docs.items():
        st.text(f"{name} ({len(doc['chunks'])} chunks)")
    st.caption(f"Retriever: {bot.store.embedder.name}")

history = st.session_state.setdefault("history", [])
for old in history:
    st.chat_message("user").write(old["question"])
    with st.chat_message("assistant"):
        show(old)

question = st.chat_input("Ask about policies, orders, refunds or tickets")
if question:
    st.chat_message("user").write(question)
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            result = bot.ask(question)
        show(result)
    history.append(result)
