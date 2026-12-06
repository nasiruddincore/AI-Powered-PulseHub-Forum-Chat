import streamlit as st

MULTI_COLOR_CSS = """
<style>
/* App background gradient */
[data-testid="stAppViewContainer"] {
    background: linear-gradient(135deg, #f8fafc 0%, #eef2ff 45%, #fdf2f8 100%);
}

/* Sidebar vibrant gradient */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #1e1b4b 0%, #312e81 55%, #4c1d95 100%);
    color: #ffffff;
}
[data-testid="stSidebar"] * {
    color: #f8fafc;
}
[data-testid="stSidebar"] .stButton button {
    background: linear-gradient(90deg, #06b6d4 0%, #8b5cf6 100%);
    color: #ffffff;
    border: none;
    font-weight: 600;
}

/* Colorful section banners per tab/page */
.page-banner-forum {
    background: linear-gradient(90deg, #2563eb 0%, #06b6d4 55%, #10b981 100%);
    color: #ffffff;
    padding: 14px 20px;
    border-radius: 14px;
    margin-bottom: 14px;
    box-shadow: 0 6px 18px rgba(37, 99, 235, 0.18);
}
.page-banner-chat {
    background: linear-gradient(90deg, #7c3aed 0%, #ec4899 55%, #f97316 100%);
    color: #ffffff;
    padding: 14px 20px;
    border-radius: 14px;
    margin-bottom: 14px;
    box-shadow: 0 6px 18px rgba(236, 72, 153, 0.18);
}
.page-banner-mod {
    background: linear-gradient(90deg, #e11d48 0%, #f59e0b 55%, #8b5cf6 100%);
    color: #ffffff;
    padding: 14px 20px;
    border-radius: 14px;
    margin-bottom: 14px;
    box-shadow: 0 6px 18px rgba(225, 29, 72, 0.18);
}
.page-banner-analytics {
    background: linear-gradient(90deg, #0d9488 0%, #2563eb 55%, #9333ea 100%);
    color: #ffffff;
    padding: 14px 20px;
    border-radius: 14px;
    margin-bottom: 14px;
    box-shadow: 0 6px 18px rgba(13, 148, 136, 0.18);
}

/* Colored tag pills & score badges */
.tag-pill {
    display: inline-block;
    padding: 2px 10px;
    margin-right: 6px;
    margin-bottom: 4px;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 600;
    color: #ffffff;
    background: linear-gradient(90deg, #0ea5e9, #6366f1);
}
.score-badge {
    display: inline-block;
    padding: 6px 12px;
    border-radius: 12px;
    font-weight: 700;
    color: #ffffff;
    background: linear-gradient(135deg, #10b981, #059669);
    text-align: center;
}
.chat-bubble {
    padding: 8px 12px;
    margin-bottom: 8px;
    border-radius: 12px;
    background: linear-gradient(90deg, rgba(99, 102, 241, 0.10), rgba(236, 72, 153, 0.10));
    border-left: 4px solid #ec4899;
}
.alert-card-unread {
    padding: 10px 14px;
    margin-bottom: 8px;
    border-radius: 10px;
    background: linear-gradient(90deg, rgba(245, 158, 11, 0.16), rgba(236, 72, 153, 0.14));
    border-left: 4px solid #f59e0b;
}
.alert-card-read {
    padding: 10px 14px;
    margin-bottom: 8px;
    border-radius: 10px;
    background: rgba(16, 185, 129, 0.10);
    border-left: 4px solid #10b981;
}
</style>
"""


def apply_multi_color_theme() -> None:
    st.markdown(MULTI_COLOR_CSS, unsafe_allow_html=True)