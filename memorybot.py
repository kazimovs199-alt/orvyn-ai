import re
import sqlite3
import uuid
from datetime import datetime
from openai import OpenAI
import streamlit as st

DB_PATH = "orvyn_chats.db"

USER_AVATAR = "🧿"
BOT_AVATAR = "🔮"

DEFAULT_SYSTEM_PROMPT = (
    "Sən faydalı, səmimi və aydın cavablar verən AI köməkçisisən. "
    "Riyazi və fiziki düsturları heç vaxt [ ... ] və ya ( ... ) kvadrat/dairəvi mötərizədə xam şəkildə yazma; "
    "blok düsturları həmişə $$ ... $$, sətiriçi düsturları isə $ ... $ daxilində yaz."
)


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


def format_math_text(text: str) -> str:
    if not text:
        return text

    # Control simvolları kimi oxunmuş \f və \t ardıcıllıqlarını bərpa et
    text = text.replace("\x0c", "\\f").replace("\x09", "\\t")

    math_tokens = (
        "\\frac",
        "\\text",
        "\\sqrt",
        "\\sum",
        "\\int",
        "\\prod",
        "\\lim",
        "\\cdot",
        "\\times",
        "\\div",
        "\\pm",
        "\\approx",
        "\\neq",
        "\\leq",
        "\\geq",
        "_",
        "^",
        "=",
    )

    def replace_bracket_math(match):
        expr = match.group(1).strip()
        if any(token in expr for token in math_tokens):
            return f"\n$$\n{expr}\n$$\n"
        return match.group(0)

    text = re.sub(r"\[\s*(.+?)\s*\]", replace_bracket_math, text, flags=re.DOTALL)
    return text


def typing_indicator_html():
    return """
    <div class="wa-typing-wrap">
        <span class="wa-typing-label">ORVYN AI yazır</span>
        <span class="wa-dots">
            <span></span>
            <span></span>
            <span></span>
        </span>
    </div>
    """


st.set_page_config(
    page_title="ORVYN AI",
    page_icon="🔮",
    layout="wide",
    initial_sidebar_state="auto",
)

st.markdown(
    """
    <style>
        .stApp {
            background: radial-gradient(circle at top left, #171c36 0%, #0b0e1a 48%, #070911 100%);
            color: #eef2ff;
            overflow-x: hidden;
        }

        .block-container {
            max-width: 1000px;
            padding-top: 2.5rem;
            padding-bottom: 6.5rem;
            padding-left: 1.5rem;
            padding-right: 1.5rem;
        }

        section[data-testid="stSidebar"] {
            background: rgba(15, 19, 36, 0.94);
            backdrop-filter: blur(12px);
            border-right: 1px solid rgba(139, 92, 246, 0.22);
        }

        section[data-testid="stSidebar"] .block-container {
            padding-top: 2rem;
            padding-bottom: 2rem;
        }

        .orvyn-brand {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            padding: 7px 14px;
            border-radius: 999px;
            background: rgba(139, 92, 246, 0.16);
            border: 1px solid rgba(167, 139, 250, 0.38);
            box-shadow: 0 0 18px rgba(124, 58, 237, 0.18);
            margin-top: 6px;
            margin-bottom: 14px;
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
        }

        .orvyn-sub-text {
            font-size: 0.74rem;
            color: #a5b4fc;
            margin-bottom: 10px;
            display: block;
        }

        div[data-testid="stChatMessage"] {
            background: rgba(20, 26, 48, 0.72);
            border: 1px solid rgba(148, 163, 184, 0.15);
            border-radius: 14px;
            padding: 12px 14px;
            margin-bottom: 12px;
            backdrop-filter: blur(8px);
        }

        div[data-testid="stChatMessage"] p,
        div[data-testid="stChatMessage"] li,
        div[data-testid="stChatMessage"] code {
            overflow-wrap: anywhere;
            word-break: break-word;
        }

        div[data-testid="stChatMessage"] pre {
            overflow-x: auto;
        }

        /* WhatsApp tipli 3 nöqtə yazma animasiyası */
        .wa-typing-wrap {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            padding: 2px 4px;
        }

        .wa-typing-label {
            font-size: 0.84rem;
            color: #cbd5e1;
            letter-spacing: 0.02em;
        }

        .wa-dots {
            display: inline-flex;
            align-items: center;
            gap: 4px;
        }

        .wa-dots span {
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background: #c4b5fd;
            display: inline-block;
            animation: waBounce 1.35s infinite ease-in-out;
        }

        .wa-dots span:nth-child(2) {
            animation-delay: 0.18s;
        }

        .wa-dots span:nth-child(3) {
            animation-delay: 0.36s;
        }

        @keyframes waBounce {
            0%, 60%, 100% {
                transform: translateY(0px);
                opacity: 0.4;
            }
            30% {
                transform: translateY(-5px);
                opacity: 1;
            }
        }

        div.stButton {
            margin-bottom: 6px;
        }

        div.stButton > button {
            border-radius: 10px;
            border: 1px solid rgba(139, 92, 246, 0.28);
            background: rgba(25, 32, 58, 0.78);
            color: #e2e8f0;
            transition: all 0.18s ease;
            min-height: 2.4rem;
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
            background: transparent;
            border: none;
            box-shadow: none;
        }

        div[data-testid="stChatInput"] > div {
            background: linear-gradient(135deg, rgba(23, 28, 54, 0.96) 0%, rgba(11, 14, 26, 0.96) 55%, rgba(7, 9, 17, 0.96) 100%);
            border: 1px solid rgba(139, 92, 246, 0.42);
            border-radius: 14px;
            box-shadow: 0 0 18px rgba(124, 58, 237, 0.16);
            overflow: hidden;
        }

        div[data-testid="stChatInput"] textarea {
            background: transparent;
            background-color: transparent;
            color: #f8fafc;
            border: none;
            box-shadow: none;
            font-size: 0.95rem;
        }

        div[data-testid="stChatInput"] textarea::placeholder {
            color: #94a3b8;
        }

        div[data-testid="stChatInput"] button {
            background: transparent;
            border: none;
            color: #a78bfa;
        }

        @media (max-width: 768px) {
            .block-container {
                padding-top: 3rem;
                padding-bottom: 6rem;
                padding-left: 0.9rem;
                padding-right: 0.9rem;
            }

            .orvyn-brand {
                padding: 6px 12px;
                margin-top: 8px;
                margin-bottom: 12px;
            }

            .orvyn-title-text {
                font-size: 0.88rem;
            }

            div[data-testid="stChatMessage"] {
                padding: 10px 12px;
                margin-bottom: 10px;
                font-size: 0.92rem;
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
        <span class="orvyn-sub-text">Söhbət arxivi və tənzimləmələr</span>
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
        col1, col2 = st.columns([5, 1.2])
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
            value=DEFAULT_SYSTEM_PROMPT,
        )

st.markdown(
    """
    <div class="orvyn-brand">
        <span class="orvyn-dot"></span>
        <span class="orvyn-title-text">ORVYN AI</span>
        <span class="orvyn-sub-text" style="display:inline; margin:0;">• Workspace</span>
    </div>
    """,
    unsafe_allow_html=True,
)

active_id = st.session_state.active_conv_id
messages = get_messages(active_id)

for msg in messages:
    with st.chat_message(msg["role"], avatar=get_avatar(msg["role"])):
        st.markdown(format_math_text(msg["content"]))

user_input = st.chat_input("Mesajını yaz...")

if user_input:
    if not api_key:
        st.error("API açarı tapılmadı. Streamlit Secrets və ya Ayarlar bölməsini yoxla.")
        st.stop()

    if not messages:
        rename_conversation(active_id, user_input.strip())

    add_message(active_id, "user", user_input)
    with st.chat_message("user", avatar=get_avatar("user")):
        st.markdown(format_math_text(user_input))

    history = get_messages(active_id)
    api_messages = [{"role": "system", "content": system_prompt}] + history

    with st.chat_message("assistant", avatar=get_avatar("assistant")):
        typing_placeholder = st.empty()
        typing_placeholder.markdown(typing_indicator_html(), unsafe_allow_html=True)

        try:
            client = OpenAI(api_key=api_key, base_url=base_url)
            response = client.chat.completions.create(
                model=model_name,
                messages=api_messages,
            )
            reply = response.choices[0].message.content
        except Exception as e:
            reply = f"Xəta baş verdi: {e}"

        formatted_reply = format_math_text(reply)
        typing_placeholder.markdown(formatted_reply)

    add_message(active_id, "assistant", reply)
    st.rerun()
