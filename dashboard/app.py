import streamlit as st
import pymongo
import pandas as pd
import plotly.express as px
import os
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="UX Analytics Dashboard", layout="wide")

# Connect to MongoDB
MONGO_URI = os.getenv("MONGO_URI")

@st.cache_resource
def init_connection():
    return pymongo.MongoClient(MONGO_URI, tls=True, tlsAllowInvalidCertificates=True)

client = init_connection()
db = client["scroll_ai_tracker"]
collection = db.insights

# Fetch data
def fetch_data():
    docs = list(collection.find({}, {"_id": 0}))
    df = pd.DataFrame(docs)

    # Ensure required columns exist
    required_cols = [
        "attention_score",
        "section_type",
        "engagement_level",
        "timestamp",
        "reason",
        "url",
        "key_content_summary"
    ]

    for col in required_cols:
        if col not in df.columns:
            df[col] = None

    # Clean data
    df["attention_score"] = pd.to_numeric(df["attention_score"], errors="coerce").fillna(0)
    df["section_type"] = df["section_type"].fillna("unknown").str.lower()
    df["engagement_level"] = df["engagement_level"].fillna("Unknown")
    df["timestamp"] = pd.to_numeric(df["timestamp"], errors="coerce").fillna(0)

    return df


st.title("Intelligent UX Analytics Dashboard")
st.markdown("View insights gathered by the AI-powered Chrome Extension.")

# Refresh button
if st.button("Refresh Data"):
    st.rerun()

df = fetch_data()

if df.empty:
    st.info("No data available. Please generate some events using the Chrome Extension.")
else:
    # =======================
    # 🔥 METRICS
    # =======================
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total Interactions Tracked", len(df))

    with col2:
        avg_score = df["attention_score"].mean()
        st.metric("Avg Attention Score", f"{avg_score:.1f}/100")

    with col3:
        # ✅ FIX: remove 'unknown'
        valid_sections = df[df["section_type"].isin(["product", "listing"])]

        if not valid_sections.empty:
            top_section = valid_sections["section_type"].mode()[0]
        else:
            top_section = "N/A"

        st.metric("Most Interacted Section", top_section)

    st.markdown("---")

    # =======================
    # 🔥 CHARTS
    # =======================
    col1, col2 = st.columns(2)

    # Remove noisy values
    df_clean = df[df["engagement_level"] != "Unknown"]

    with col1:
        st.subheader("Engagement Level Distribution")
        fig_eng = px.pie(
            df_clean,
            names="engagement_level",
            hole=0.3,
            color_discrete_sequence=px.colors.sequential.Teal
        )
        st.plotly_chart(fig_eng, use_container_width=True)

    with col2:
        st.subheader("Interactions by Section Type")
        fig_sec = px.bar(
            df_clean,
            x="section_type",
            color="engagement_level",
            barmode="group",
            color_discrete_sequence=px.colors.sequential.Viridis
        )
        fig_sec.update_layout(
            xaxis_title="Section Type",
            yaxis_title="Count"
        )
        st.plotly_chart(fig_sec, use_container_width=True)

    st.markdown("---")

    # =======================
    # 🔥 RECENT INSIGHTS
    # =======================
    st.subheader("Latest UX Insights (RAG + Vision LLM)")

    recent_df = df.sort_values(by="timestamp", ascending=False).head(10)

    for _, row in recent_df.iterrows():
        with st.expander(f"{row['engagement_level']} Engagement on {row['section_type']}"):

            st.write(f"**URL:** {row['url']}")
            st.write(f"**Attention Score:** {row['attention_score']}")
            st.write(f"**Trigger Reason:** {row['reason']}")
            st.write(f"**Summary:** {row['key_content_summary']}")

            if pd.notna(row.get('scroll_behavior')):
                st.write("**Scroll Tracking:**", row['scroll_behavior'])

            if pd.notna(row.get('click_activity')):
                st.write("**Click Activity:**", row['click_activity'])