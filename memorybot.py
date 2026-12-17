import sqlite3
import uuid
from datetime import datetime
from openai import OpenAI
import streamlit as st

DB_PATH = "orvyn_chats.db"

USER_AVATAR = "🧿"
BOT_AVATAR = "🔮"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY,
            device_id TEXT NOT NULL,
            title TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    cur.execute("PRAGMA table_info(conversations)")
    columns = [row[1] for row in cur.fetchall()]
    if "device_id" not in columns:
        cur.execute(
            "ALTER TABLE conversations ADD COLUMN device_id TEXT NOT NULL DEFAULT 'default'"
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


def get_device_id():
    if "device" in st.query_params and st.query_params["device"]:
        return st.query_params["device"]
    new_device_id = str(uuid.uuid4())[:8]
    st.query_params["device"] = new_device_id
    return new_device_id


def create_conversation(device_id, title="Yeni söhbət"):
    conv_id = str(uuid.uuid4())
    now = datetime.utcnow().isoformat()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO conversations (id, device_id, title, created_at) VALUES (?, ?, ?, ?)",
        (conv_id, device_id, title, now),
    )
    conn.commit()
    conn.close()
    return conv_id


def rename_conversation(conv_id, title):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "UPDATE conversations SET title = ? WHERE id = ?",
        (title[:45], conv_id),
    )
    conn.commit()
    conn.close()


def delete_conversation(conv_id, device_id):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("DELETE FROM messages WHERE conversation_id = ?", (conv_id,))
    cur.execute(
        "DELETE FROM conversations WHERE id = ? AND device_id = ?",
        (conv_id, device_id),
    )
    conn.commit()
    conn.close()


def get_conversations(device_id):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT id, title FROM conversations WHERE device_id = ? ORDER BY rowid DESC",
        (device_id,),
    )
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


def get_avatar(role):
    return BOT_AVATAR if role == "assistant" else USER_AVATAR


st.set_page_config(
    page_title="ORVYN AI",
    page_icon="🔮",
    layout="wide",
    initial_sidebar_state="auto",
)

st.markdown(
    """
    <style>
        html, body, .stApp {
            max-width: 100vw !important;
            overflow-x: hidden !important;
        }

        .stApp {
            background: radial-gradient(circle at top left, #171c36 0%, #0b0e1a 48%, #070911 100%);
            color: #eef2ff;
        }

        .block-container {
            max-width: 1050px !important;
            padding-top: 1.5rem !important;
            padding-bottom: 6rem !important;
            padding-left: 1.5rem !important;
            padding-right: 1.5rem !important;
        }

        section[data-testid="stSidebar"] {
            background: rgba(15, 19, 36, 0.92);
            backdrop-filter: blur(12px);
            border-right: 1px solid rgba(139, 92, 246, 0.22);
        }

        .orvyn-brand {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            padding: 6px 12px;
            border-radius: 999px;
            background: rgba(139, 92, 246, 0.14);
            border: 1px solid rgba(167, 139, 250, 0.35);
            box-shadow: 0 0 18px rgba(124, 58, 237, 0.18);
            margin-bottom: 10px;
            max-width: 100%;
        }

        .orvyn-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            flex-shrink: 0;
            background: #a78bfa;
            box-shadow: 0 0 10px #a78bfa;
        }

        .orvyn-title-text {
            font-size: 0.95rem;
            font-weight: 700;
            letter-spacing: 0.1em;
            color: #f5f3ff;
            white-space: nowrap;
        }

        .orvyn-sub-text {
            font-size: 0.72rem;
            color: #a5b4fc;
            letter-spacing: 0.04em;
        }

        div[data-testid="stChatMessage"] {
            background: rgba(20, 26, 48, 0.68);
            border: 1px solid rgba(148, 163, 184, 0.14);
            border-radius: 14px;
            padding: 10px 14px;
            margin-bottom: 8px;
            backdrop-filter: blur(8px);
            max-width: 100% !important;
        }

        div[data-testid="stChatMessage"] p,
        div[data-testid="stChatMessage"] li,
        div[data-testid="stChatMessage"] code {
            overflow-wrap: anywhere !important;
            word-break: break-word !important;
        }

        div[data-testid="stChatMessage"] pre {
            max-width: 100% !important;
            overflow-x: auto !important;
        }

        div.stButton > button {
            border-radius: 10px;
            border: 1px solid rgba(139, 92, 246, 0.28);
            background: rgba(25, 32, 58, 0.75);
            color: #e2e8f0;
            transition: all 0.18s ease;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }

        div.stButton > button:hover {
            border-color: #a78bfa;
            background: rgba(109, 40, 217, 0.28);
            color: #ffffff;
        }

        div[data-testid="stBottom"],
        div[data-testid="stBottom"] > div,
        div[data-testid="stChatInput"],
        div[data-testid="stChatInput"] > div > div {
            background: transparent !important;
            border: none !important;
            box-shadow: none !important;
            max-width: 100% !important;
        }

        div[data-testid="stChatInput"] > div {
            background: linear-gradient(135deg, rgba(23, 28, 54, 0.96) 0%, rgba(11, 14, 26, 0.96) 55%, rgba(7, 9, 17, 0.96) 100%) !important;
            border: 1px solid rgba(139, 92, 246, 0.42) !important;
            border-radius: 14px !important;
            box-shadow: 0 0 18px rgba(124, 58, 237, 0.16) !important;
            overflow: hidden !important;
        }

        div[data-testid="stChatInput"] textarea {
            background: transparent !important;
            background-color: transparent !important;
            color: #f8fafc !important;
            border: none !important;
            box-shadow: none !important;
            font-size: 0.95rem !important;
        }

        div[data-testid="stChatInput"] textarea::placeholder {
            color: #94a3b8 !important;
        }

        div[data-testid="stChatInput"] button {
            background: transparent !important;
            border: none !important;
            color: #a78bfa !important;
        }

        /* Telefon və kiçik ekranlar üçün uyğunlaşdırma */
        @media (max-width: 768px) {
            .block-container {
                padding-top: 1rem !important;
                padding-bottom: 5.5rem !important;
                padding-left: 0.7rem !important;
                padding-right: 0.7rem !important;
            }

            .orvyn-brand {
                padding: 5px 10px;
                gap: 6px;
                margin-bottom: 8px;
            }

            .orvyn-title-text {
                font-size: 0.84rem;
                letter-spacing: 0.08em;
            }

            .orvyn-sub-text {
                font-size: 0.66rem;
            }

            div[data-testid="stChatMessage"] {
                padding: 8px 10px;
                border-radius: 12px;
                font-size: 0.9rem;
            }

            div.stButton > button {
                padding: 0.35rem 0.55rem !important;
                font-size: 0.82rem !important;
            }

            div[data-testid="stChatInput"] > div {
                border-radius: 12px !important;
            }

            div[data-testid="stChatInput"] textarea {
                font-size: 0.9rem !important;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)

init_db()
device_id = get_device_id()

if "active_conv_id" not in st.session_state or st.session_state.get("device_id") != device_id:
    st.session_state.device_id = device_id
    convs = get_conversations(device_id)
    st.session_state.active_conv_id = convs[0][0] if convs else create_conversation(device_id)

with st.sidebar:
    st.markdown(
        """
        <div class="orvyn-brand">
            <span class="orvyn-dot"></span>
            <span class="orvyn-title-text">ORVYN AI</span>
        </div>
        <div class="orvyn-sub-text">Söhbət arxivi və tənzimləmələr</div>
        """,
        unsafe_allow_html=True,
    )

    if st.button("+ Yeni söhbət", use_container_width=True):
        st.session_state.active_conv_id = create_conversation(device_id)
        st.rerun()

    st.divider()
    st.caption(f"CİHAZ ID: {device_id}")
    st.caption("KÖHNƏ SÖHBƏTLƏR")

    conversations = get_conversations(device_id)
    for conv_id, title in conversations:
        col1, col2 = st.columns([6, 1.3])
        is_current = conv_id == st.session_state.active_conv_id
        label = f"✦ {title}" if is_current else title
        if col1.button(label, key=f"open_{conv_id}", use_container_width=True):
            st.session_state.active_conv_id = conv_id
            st.rerun()
        if col2.button("×", key=f"del_{conv_id}", use_container_width=True):
            delete_conversation(conv_id, device_id)
            remaining = get_conversations(device_id)
            st.session_state.active_conv_id = (
                remaining[0][0] if remaining else create_conversation(device_id)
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

st.markdown(
    """
    <div class="orvyn-brand">
        <span class="orvyn-dot"></span>
        <span class="orvyn-title-text">ORVYN AI</span>
        <span class="orvyn-sub-text">• Workspace</span>
    </div>
    """,
    unsafe_allow_html=True,
)

active_id = st.session_state.active_conv_id
messages = get_messages(active_id)

for msg in messages:
    with st.chat_message(msg["role"], avatar=get_avatar(msg["role"])):
        st.markdown(msg["content"])

user_input = st.chat_input("Mesajını yaz...")

if user_input:
    if not api_key:
        st.error("API açarı tapılmadı. Streamlit Secrets və ya Ayarlar bölməsini yoxla.")
        st.stop()

    if not messages:
        rename_conversation(active_id, user_input.strip())

    add_message(active_id, "user", user_input)
    with st.chat_message("user", avatar=get_avatar("user")):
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
    with st.chat_message("assistant", avatar=get_avatar("assistant")):
        st.markdown(reply)
    st.rerun()
