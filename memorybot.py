import streamlit as st
from openai import OpenAI

st.set_page_config(page_title="🧠 MemoryBot 🤖", layout="wide")
st.title("ORVYN AI")

if "messages" not in st.session_state:
    st.session_state.messages = []

if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = True

# Yan menyu ayarları
with st.sidebar:
    st.header("Ayarlar")
    dark_mode = st.toggle(
        "🌙 Qara Tema (Dark Mode)",
        value=st.session_state.dark_mode,
    )
    st.session_state.dark_mode = dark_mode

api_key = st.text_input(
    "API Açarı",
    type="password",
    value=st.secrets.get("GROQ_API_KEY", ""),
)    )
    base_url = st.text_input(
        "Base URL (İstəyə bağlı)",
        value="https://api.groq.com/openai/v1",
        placeholder="Boş buraxsan OpenAI işləyər",
    )
    model_name = st.text_input("Model adı", value="openai/gpt-oss-20b")
    system_prompt = st.text_area(
        "AI Xarakteri (System Prompt)",
        value="Sən faydalı, səmimi və aydın cavablar verən AI köməkçisisən.",
    )
    if st.button("Yeni Söhbət", type="primary"):
        st.session_state.messages = []
        st.rerun()

# Tema tətbiqi
if st.session_state.dark_mode:
    st.markdown(
        """
        <style>
        .stApp {
            background-color: #0e1117;
            color: #fafafa;
        }
        [data-testid="stSidebar"] {
            background-color: #161b22;
        }
        [data-testid="stChatMessage"] {
            background-color: #1f242c;
            border-radius: 10px;
            padding: 10px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        """
        <style>
        .stApp {
            background-color: #ffffff;
            color: #000000;
        }
        [data-testid="stSidebar"] {
            background-color: #f0f2f6;
        }
        [data-testid="stChatMessage"] {
            background-color: #f8f9fa;
            border-radius: 10px;
            padding: 10px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

# Mövcud mesajları göstər
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Yazı yazma yeri
prompt = st.chat_input("Mesajınızı yazın...")

if prompt:
    clean_api_key = api_key.strip()
    clean_base_url = base_url.strip()
    clean_model = model_name.strip()

    if not clean_api_key:
        st.error("Xəta: API açarı boşdur.")
        st.stop()

    if not clean_model:
        st.error("Xəta: Model adı boşdur.")
        st.stop()

    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    client_kwargs = {
        "api_key": clean_api_key,
        "timeout": 30.0,
    }
    if clean_base_url:
        client_kwargs["base_url"] = clean_base_url

    client = OpenAI(**client_kwargs)
    full_messages = [{"role": "system", "content": system_prompt}] + st.session_state.messages

    with st.chat_message("assistant"):
        try:
            response = client.chat.completions.create(
                model=clean_model,
                messages=full_messages,
            )
            reply = response.choices[0].message.content
            st.markdown(reply)
            st.session_state.messages.append({"role": "assistant", "content": reply})
        except Exception as e:
            st.error(f"Xəta baş verdi: {type(e).__name__}: {e}")
