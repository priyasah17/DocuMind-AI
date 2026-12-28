
import time
import requests
import streamlit as st

# ==================================================
# DOCUMIND AI - MAIN APPLICATION
# ==================================================

st.set_page_config(
    page_title="DocuMind AI",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

import os
API_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")
CONNECT_TIMEOUT = 10
REQUEST_TIMEOUT = 90

# ==================================================
# PROFESSIONAL WEBSITE DESIGN
# ==================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');

:root {
    --bg: #f7fbff;
    --panel: #ffffff;
    --border: #cfe3f5;
    --text: #073b5c;
    --muted: #4a6b84;
    --accent: #0284c7;
}

.stApp {
    background:
        radial-gradient(ellipse at 10% 0%, #bae6fd88, transparent 35%),
        radial-gradient(ellipse at 90% 10%, #a5f3fc66, transparent 30%),
        var(--bg);
    color: var(--text);
    font-family: 'DM Sans', sans-serif;
}

.block-container {
    max-width: 1400px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg,#e0f2fe,#f7fbff);
    border-right: 1px solid var(--border);
}

[data-testid="stHeader"] {
    background: transparent;
}

h1, h2, h3 {
    font-family: 'Manrope', sans-serif !important;
    color: var(--text) !important;
    letter-spacing: -0.035em;
}

p, label {
    color: #234e6b;
}

[data-testid="stCaptionContainer"] {
    color: var(--muted);
}

.hero {
    padding: 2.4rem;
    border: 1px solid #7dd3fc;
    border-radius: 24px;
    background: linear-gradient(120deg,#0369a1,#0284c7 55%,#38bdf8);
    margin-bottom: 1.5rem;
}

.kicker {
    color: #e0f2fe;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
}

.hero h1 {
    color: #ffffff !important;
    font-size: clamp(32px, 5vw, 52px);
    font-weight: 800;
    line-height: 1.12;
    margin: 12px 0;
}

.hero p {
    font-size: 16px;
    max-width: 700px;
    color: #eaf6ff;
}

.metric {
    background: linear-gradient(145deg,#ffffff,#eef7ff);
    border: 1px solid var(--border);
    border-radius: 17px;
    padding: 20px;
    min-height: 115px;
}

.metric-label {
    color: #4a6b84;
    font-size: 13px;
}

.metric-value {
    font-family: 'Manrope', sans-serif;
    font-size: 29px;
    font-weight: 800;
    color: #0369a1;
    margin-top: 8px;
}

.panel {
    background: #ffffff;
    border: 1px solid var(--border);
    border-radius: 18px;
    padding: 20px;
    margin-bottom: 15px;
}

.section-label {
    color: #0284c7;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
}

.stButton > button {
    border: 1px solid #bae6fd;
    background: #e0f2fe;
    color: #075985;
    border-radius: 11px;
    min-height: 43px;
    font-weight: 600;
}

.stButton > button:hover {
    border-color: #0284c7;
    color: #075985;
    background: #bae6fd;
}

.stButton > button[kind="primary"] {
    background: linear-gradient(120deg,#0369a1,#0ea5e9);
    border: none;
    color: #ffffff !important;
}

.stTextInput input,
.stTextArea textarea {
    background: #ffffff;
    color: #073b5c;
    border: 1px solid #bae6fd;
    border-radius: 10px;
}

[data-baseweb="select"] > div {
    background: #ffffff;
    border-color: #bae6fd;
}

[data-testid="stFileUploader"] {
    background: #ffffff;
    border: 1px dashed #38bdf8;
    border-radius: 15px;
    padding: 12px;
}

[data-testid="stChatMessage"] {
    background: #ffffff;
    border: 1px solid var(--border);
    border-radius: 15px;
    padding: 15px;
}

[data-testid="stChatInput"] {
    background: #ffffff;
    border: 1px solid #7dd3fc;
    border-radius: 13px;
}

[data-testid="stExpander"] {
    background: #ffffff;
    border: 1px solid var(--border);
    border-radius: 12px;
}

.footer {
    text-align: center;
    color: #5b7d96;
    font-size: 12px;
    padding: 25px 0 5px;
}

@media(max-width: 768px) {
    .block-container {
        padding: 1rem 0.8rem 2rem;
    }

    .hero {
        padding: 1.4rem;
    }
}

    [data-testid="stSidebar"] p, [data-testid="stSidebar"] label, [data-testid="stSidebar"] span { color: #073b5c !important; }
    [data-baseweb="select"] span, [data-baseweb="menu"] li, [data-baseweb="popover"] li { color: #073b5c !important; background: #ffffff; }
    [data-testid="stFileUploader"] section { background: #f0f9ff; color: #073b5c; }
    [data-testid="stChatInput"] textarea { background: #ffffff; color: #073b5c; }
    ::placeholder { color: #6b8aa3 !important; opacity: 1; }
</style>
""", unsafe_allow_html=True)


# ==================================================
# SESSION STATE
# ==================================================

defaults = {
    "chat_history": [],
    "selected_document_ids": [],
    "page": "Dashboard",
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==================================================
# NAVIGATION CALLBACK
# ==================================================

def navigate_to(destination):
    st.session_state.page = destination


# ==================================================
# PRIVATE VISITOR SESSION
# ==================================================

def create_visitor_session():
    response = requests.post(
        f"{API_URL}/session",
        timeout=(CONNECT_TIMEOUT, 20),
    )
    response.raise_for_status()

    data = response.json()

    st.session_state.session_token = data["token"]
    st.session_state.session_expires_at = data["expires_at"]


def ensure_visitor_session():
    token = st.session_state.get("session_token")
    expiry = st.session_state.get("session_expires_at")

    if not token or not expiry or time.time() >= expiry:
        create_visitor_session()
        st.session_state.chat_history = []
        st.session_state.selected_document_ids = []


try:
    ensure_visitor_session()

except requests.RequestException as error:
    st.error(
        "Could not connect to the DocuMind AI backend. "
        "Please refresh the application."
    )
    st.caption(f"Connection details: {error}")
    st.stop()


def headers():
    return {
        "Authorization": (
            f"Bearer {st.session_state.session_token}"
        )
    }


# ==================================================
# BACKEND API FUNCTIONS
# ==================================================

def get_documents():
    response = requests.get(
        f"{API_URL}/documents",
        headers=headers(),
        timeout=(CONNECT_TIMEOUT, 20),
    )
    response.raise_for_status()
    return response.json().get("documents", [])


def upload_documents(uploaded_files):
    files = [
        ("files", (file.name, file.getvalue(), "application/pdf"))
        for file in uploaded_files
    ]

    response = requests.post(
        f"{API_URL}/documents/upload",
        files=files,
        headers=headers(),
        timeout=300,
    )
    response.raise_for_status()
    return response.json()


def delete_document(document_id):
    response = requests.delete(
        f"{API_URL}/documents/{document_id}",
        headers=headers(),
        timeout=30,
    )
    response.raise_for_status()
    return response.json() if response.content else {}


def ask_documents(document_ids, question):
    response = requests.post(
        f"{API_URL}/documents/ask-multiple",
        json={
            "document_ids": document_ids,
            "query": question,
            "k": 3,
        },
        headers=headers(),
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    return response.json()


# ==================================================
# SOURCE DISPLAY
# ==================================================

def display_sources(sources):
    if not sources:
        st.caption("No source passages were returned.")
        return

    with st.expander(
        f"📚 Sources used · {len(sources)} passage(s)"
    ):
        for index, source in enumerate(sources, start=1):
            metadata = source.get("metadata") or {}

            filename = (
                source.get("filename")
                or source.get("file_name")
                or metadata.get("filename")
                or "Unknown PDF"
            )

            page_number = (
                source.get("page")
                or source.get("page_number")
                or metadata.get("page_number")
                or source.get("page_num")
            )

            content = (
                source.get("content")
                or source.get("text")
                or source.get("page_content")
                or ""
            )

            st.markdown(f"**Source {index}: {filename}**")

            if page_number is not None:
                st.caption(f"Page {page_number}")

            if content:
                st.info(content)


# ==================================================
# LOAD DOCUMENTS
# ==================================================

try:
    documents = get_documents()

except requests.RequestException:
    documents = []


processed_documents = [
    doc for doc in documents
    if doc.get("status") == "processed"
]

processed_count = len(processed_documents)


# ==================================================
# SIDEBAR NAVIGATION
# ==================================================

pages = ["Dashboard", "My Documents", "AI Assistant"]

with st.sidebar:

    st.markdown(
        """
        <div style="padding:10px 0 20px;">
            <div style="font-size:29px;">📚</div>
            <div style="font-size:23px;font-weight:800;color:#073b5c;">
                DocuMind AI
            </div>
            <div style="font-size:12px;color:#4a6b84;">
                Intelligent Document Workspace
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.divider()

    st.markdown("### WORKSPACE")

    # The radio owns the page key.
    # Navigation buttons update it through callbacks.
    page = st.radio(
        "NAVIGATION",
        pages,
        key="page",
        label_visibility="collapsed",
    )

    st.divider()

    st.markdown("### SYSTEM STATUS")

    if st.button(
        "Check backend",
        use_container_width=True,
    ):
        try:
            health = requests.get(
                f"{API_URL}/health",
                timeout=10,
            )
            health.raise_for_status()
            st.success("Backend connected")

        except requests.RequestException:
            st.error("Backend unavailable")

    st.success("Private session active")

    st.caption(f"{len(documents)} PDF(s) in your library")
    st.caption("Created by Priya Sah")

    st.divider()

    st.markdown("### DOCUMENT LIBRARY")

    if not documents:
        st.caption("No documents uploaded yet.")

    for doc in documents:
        filename = doc.get("filename", "Untitled PDF")
        status = doc.get("status", "unknown")
        doc_id = doc.get("document_id", "")

        with st.expander(f"📄 {filename}"):

            st.caption(f"Status: {status}")

            confirmed = st.checkbox(
                "Confirm deletion",
                key=f"confirm_{doc_id}",
            )

            if st.button(
                "Delete document",
                key=f"delete_{doc_id}",
                use_container_width=True,
            ):

                if not confirmed:
                    st.warning("Please confirm deletion.")

                else:
                    try:
                        delete_document(doc_id)

                        st.session_state.chat_history = [
                            message
                            for message in st.session_state.chat_history
                            if doc_id not in message.get(
                                "document_ids", []
                            )
                        ]

                        st.session_state.selected_document_ids = [
                            item
                            for item in st.session_state.selected_document_ids
                            if item != doc_id
                        ]

                        st.success("Document deleted.")
                        st.rerun()

                    except requests.RequestException as error:
                        st.error(f"Delete failed: {error}")

    st.divider()

    if st.button(
        "Clear chat history",
        use_container_width=True,
    ):
        st.session_state.chat_history = []
        st.rerun()

    st.caption("FastAPI · Streamlit · FAISS · Groq · OCR")


# ==================================================
# DASHBOARD
# ==================================================

if page == "Dashboard":

    st.markdown(
        """
        <div class="hero">
            <div class="kicker">AI-powered knowledge workspace</div>
            <h1>Turn your documents<br>into knowledge.</h1>
            <p>
                Upload your PDFs, ask intelligent questions,
                and discover information across your documents
                with AI-powered search.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown(
            f"""
            <div class="metric">
                <div class="metric-label">TOTAL DOCUMENTS</div>
                <div class="metric-value">{len(documents)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col2:
        st.markdown(
            f"""
            <div class="metric">
                <div class="metric-label">READY TO SEARCH</div>
                <div class="metric-value">{processed_count}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col3:
        st.markdown(
            """
            <div class="metric">
                <div class="metric-label">AI ASSISTANT</div>
                <div class="metric-value" style="font-size:21px;">
                    Ready
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.write("")
    st.markdown("## Welcome to your workspace")
    st.caption("Everything you need to work with your documents.")

    a, b = st.columns(2)

    with a:
        st.markdown(
            """
            <div class="panel">
                <h3>📄 Manage documents</h3>
                <p>Upload, organize and manage your PDF library.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.button(
            "Open document workspace",
            type="primary",
            use_container_width=True,
            on_click=navigate_to,
            args=("My Documents",),
        )

    with b:
        st.markdown(
            """
            <div class="panel">
                <h3>💬 AI Assistant</h3>
                <p>Ask questions and get answers from your PDFs.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.button(
            "Start asking questions",
            use_container_width=True,
            on_click=navigate_to,
            args=("AI Assistant",),
        )

    st.markdown("## How DocuMind AI works")

    step1, step2, step3 = st.columns(3)

    with step1:
        st.markdown(
            """
            <div class="panel">
                <h3>01 · Upload</h3>
                <p>Add your PDF documents to your private workspace.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with step2:
        st.markdown(
            """
            <div class="panel">
                <h3>02 · Process</h3>
                <p>AI processing prepares your documents for search.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with step3:
        st.markdown(
            """
            <div class="panel">
                <h3>03 · Ask</h3>
                <p>Ask questions and explore relevant source passages.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ==================================================
# DOCUMENT WORKSPACE
# ==================================================

elif page == "My Documents":

    st.markdown(
        '<div class="section-label">YOUR KNOWLEDGE BASE</div>',
        unsafe_allow_html=True,
    )

    st.title("My Documents")
    st.caption(
        "Upload and manage the PDF documents in your workspace."
    )

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(
            f"""
            <div class="metric">
                <div class="metric-label">TOTAL PDFS</div>
                <div class="metric-value">{len(documents)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col2:
        st.markdown(
            f"""
            <div class="metric">
                <div class="metric-label">PROCESSED PDFS</div>
                <div class="metric-value">{processed_count}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.write("")
    st.markdown("## Upload new documents")

    uploaded_files = st.file_uploader(
        "Choose PDF files",
        type=["pdf"],
        accept_multiple_files=True,
        help="You can upload multiple PDF documents.",
        key="main_pdf_uploader",
    )

    if st.button(
        "✨ Upload and process PDFs",
        type="primary",
        use_container_width=True,
        disabled=not uploaded_files,
    ):

        try:
            with st.spinner(
                "Uploading documents and creating search indexes..."
            ):
                result = upload_documents(uploaded_files)

            processed = result.get("documents", [])

            st.success(
                f"Successfully processed {len(processed)} document(s)."
            )

            for doc in processed:
                st.write(
                    f"📄 {doc.get('filename', 'PDF')} · "
                    f"{doc.get('chunk_count', 0)} chunks"
                )

            st.rerun()

        except requests.RequestException as error:
            st.error(f"Upload failed: {error}")

    st.divider()
    st.markdown("## Your document library")

    try:
        latest_documents = get_documents()

        if not latest_documents:
            st.info(
                "Your library is empty. Upload your first PDF above."
            )

        for doc in latest_documents:
            with st.container(border=True):
                c1, c2 = st.columns([4, 1])

                with c1:
                    st.markdown(
                        f"**📄 {doc.get('filename', 'Untitled PDF')}**"
                    )
                    st.caption(
                        f"Status: {doc.get('status', 'unknown')}"
                    )

                with c2:
                    st.caption(
                        "Ready" if doc.get("status") == "processed"
                        else "Processing"
                    )

    except requests.RequestException as error:
        st.error(f"Could not load documents: {error}")


# ==================================================
# AI ASSISTANT
# ==================================================

elif page == "AI Assistant":

    st.markdown(
        '<div class="section-label">DOCUMENT INTELLIGENCE</div>',
        unsafe_allow_html=True,
    )

    st.title("AI Assistant")
    st.caption(
        "Ask questions across your selected PDF documents."
    )

    if not processed_documents:

        st.info(
            "Upload and process at least one PDF before starting a conversation."
        )

        st.button(
            "Go to My Documents",
            type="primary",
            on_click=navigate_to,
            args=("My Documents",),
        )

    else:

        labels = {
            doc["document_id"]: doc.get("filename", "Untitled PDF")
            for doc in processed_documents
        }

        valid_ids = set(labels)

        default_ids = [
            item
            for item in st.session_state.selected_document_ids
            if item in valid_ids
        ]

        selected_ids = st.multiselect(
            "Choose documents for this conversation",
            options=list(labels.keys()),
            default=default_ids,
            format_func=lambda item: labels[item],
        )

        st.session_state.selected_document_ids = selected_ids

        st.divider()

        for message in st.session_state.chat_history:

            with st.chat_message(message["role"]):
                st.markdown(message["content"])

                if message["role"] == "assistant":
                    display_sources(message.get("sources", []))

        question = st.chat_input(
            "Ask anything about your selected documents..."
        )

        if question:

            if not selected_ids:
                st.warning("Please select at least one PDF.")

            else:

                st.session_state.chat_history.append({
                    "role": "user",
                    "content": question,
                    "document_ids": list(selected_ids),
                })

                with st.chat_message("user"):
                    st.markdown(question)

                try:
                    with st.chat_message("assistant"):

                        with st.spinner(
                            "Searching documents and generating your answer..."
                        ):
                            result = ask_documents(
                                selected_ids,
                                question,
                            )

                        answer = result.get(
                            "answer",
                            "No answer was returned.",
                        )

                        sources = result.get("sources", [])

                        st.markdown(answer)
                        display_sources(sources)

                    st.session_state.chat_history.append({
                        "role": "assistant",
                        "content": answer,
                        "sources": sources,
                        "document_ids": list(selected_ids),
                    })

                except requests.RequestException as error:
                    st.error(f"Question failed: {error}")


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.markdown(
    """
    <div class="footer">
        <strong>DocuMind AI</strong><br>
        Intelligent Multi-Document Question Answering System<br>
        Built with Python · FastAPI · Streamlit · FAISS · Groq · OCR
    </div>
    """,
    unsafe_allow_html=True,
)
