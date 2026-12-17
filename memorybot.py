import sqlite3
import uuid
from datetime import datetime
from openai import OpenAI
import streamlit as st

DB_PATH = "orvyn_chats.db"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (conversation_id) REFERENCES conversations (id) ON DELETE CASCADE
        )
        """
    )
    conn.commit()
    conn.close()


def create_conversation(title="Yeni söhbət"):
    conv_id = str(uuid.uuid4())
    now = datetime.utcnow().isoformat()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO conversations (id, title, created_at) VALUES (?, ?, ?)",
        (conv_id, title, now),
    )
    conn.commit()
    conn.close()
    return conv_id


def rename_conversation(conv_id, title):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "UPDATE conversations SET title = ? WHERE id = ?",
        (title[:50], conv_id),
    )
    conn.commit()
    conn.close()


def delete_conversation(conv_id):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("DELETE FROM messages WHERE conversation_id = ?", (conv_id,))
    cur.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))
    conn.commit()
    conn.close()


def get_conversations():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id, title FROM conversations ORDER BY rowid DESC")
    rows = cur.fetchall()
    conn.close()
    return rows


def get_messages(conv_id):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY id ASC",
        (conv_id,),
    )
    rows = [{"role": r, "content": c} for r, c in cur.fetchall()]
    conn.close()
    return rows


def add_message(conv_id, role, content):
    now = datetime.utcnow().isoformat()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO messages (conversation_id, role, content, created_at) VALUES (?, ?, ?, ?)",
        (conv_id, role, content, now),
    )
    conn.commit()
    conn.close()


st.set_page_config(page_title="ORVYN AI", layout="wide")
init_db()

if "active_conv_id" not in st.session_state:
    convs = get_conversations()
    st.session_state.active_conv_id = convs[0][0] if convs else create_conversation()

with st.sidebar:
    st.title("ORVYN AI")
    if st.button("+ Yeni söhbət", use_container_width=True):
        st.session_state.active_conv_id = create_conversation()
        st.rerun()

    st.divider()
    st.subheader("Köhnə söhbətlər")

    conversations = get_conversations()
    for conv_id, title in conversations:
        col1, col2 = st.columns([5, 1])
        is_current = conv_id == st.session_state.active_conv_id
        label = f"▶ {title}" if is_current else title
        if col1.button(label, key=f"open_{conv_id}", use_container_width=True):
            st.session_state.active_conv_id = conv_id
            st.rerun()
        if col2.button("🗑", key=f"del_{conv_id}"):
            delete_conversation(conv_id)
            remaining = get_conversations()
            st.session_state.active_conv_id = (
                remaining[0][0] if remaining else create_conversation()
            )
            st.rerun()

    st.divider()
    with st.expander("Ayarlar"):
        api_key = st.text_input(
            "API Açarı",
            type="password",
            value=st.secrets.get("GROQ_API_KEY", ""),
        )
        base_url = st.text_input(
            "Base URL",
            value="https://api.groq.com/openai/v1",
        )
        model_name = st.text_input(
            "Model adı",
            value="openai/gpt-oss-20b",
        )
        system_prompt = st.text_area(
            "Sistem təlimatı",
            value="Sən faydalı, səmimi və aydın cavablar verən AI köməkçisisən.",
        )

st.title("ORVYN AI")

active_id = st.session_state.active_conv_id
messages = get_messages(active_id)

for msg in messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

user_input = st.chat_input("Mesajını yaz...")

if user_input:
    if not api_key:
        st.error("API açarı tapılmadı. Streamlit Secrets və ya Ayarlar bölməsini yoxla.")
        st.stop()

    if not messages:
        rename_conversation(active_id, user_input.strip())

    add_message(active_id, "user", user_input)
    with st.chat_message("user"):
        st.markdown(user_input)

    history = get_messages(active_id)
    api_messages = [{"role": "system", "content": system_prompt}] + history

    try:
        client = OpenAI(api_key=api_key, base_url=base_url)
        response = client.chat.completions.create(
            model=model_name,
            messages=api_messages,
        )
        reply = response.choices[0].message.content
    except Exception as e:
        reply = f"Xəta baş verdi: {e}"

    add_message(active_id, "assistant", reply)
    with st.chat_message("assistant"):
        st.markdown(reply)
    st.rerun()
