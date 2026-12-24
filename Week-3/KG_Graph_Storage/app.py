import os
import streamlit as st
from neo4j_loader import (
    parse_txt_content,
    push_entries_to_neo4j,
    url_to_json,
    load_json_to_neo4j,
    query_neo4j,
)

st.set_page_config(
    page_title="Neo4j Aura Knowledge Graph Loader",
    page_icon="🕸️",
    layout="wide",
)
st.title("🕸️ Neo4j Aura Knowledge Graph Loader & Explorer")
st.caption(
    "Upload `.txt` files, scrape a URL into JSON, load into Neo4j Aura, and query your graph."
)

# Track JSON creation state across Streamlit reruns
if "json_ready" not in st.session_state:
    st.session_state.json_ready = False
if "json_path" not in st.session_state:
    st.session_state.json_path = None
if "json_count" not in st.session_state:
    st.session_state.json_count = 0

clear_existing = st.sidebar.checkbox("Clear existing graph before loading", value=False)
st.sidebar.info(
    "Make sure your `.env` file has `NEO4J_URI`, `NEO4J_USERNAME`, and `NEO4J_PASSWORD` set."
)

tab_files, tab_url, tab_query = st.tabs([
    "📄 Upload Text File(s)",
    "🌐 Load from URL (JSON)",
    "🔍 Query Neo4j Data",
])

# ──────────────────────────────────────────
# TAB 1: Upload one or more .txt files
# ──────────────────────────────────────────
with tab_files:
    st.subheader("Upload one or more text files")
    uploaded_files = st.file_uploader(
        "Choose .txt files (supports Q:/A: format or general paragraphs)",
        type=["txt"],
        accept_multiple_files=True,
    )

    if uploaded_files:
        st.write(f"Selected **{len(uploaded_files)}** file(s).")
        if st.button("Load Files into Neo4j Aura", type="primary"):
            all_entries = []
            for uf in uploaded_files:
                text = uf.read().decode("utf-8", errors="replace")
                all_entries.extend(parse_txt_content(text, source_name=uf.name))

            with st.spinner("Connecting and pushing data to Neo4j Aura..."):
                try:
                    count = push_entries_to_neo4j(all_entries, clear_existing=clear_existing)
                    st.success(
                        f"Successfully stored **{count}** entries from {len(uploaded_files)} file(s) into Neo4j Aura!"
                    )
                except Exception as e:
                    st.error(f"Failed to load data into Neo4j Aura: {e}")

# ──────────────────────────────────────────
# TAB 2: Provide URL -> Generate JSON -> Load
# ──────────────────────────────────────────
with tab_url:
    st.subheader("Generate JSON from a URL and load into Neo4j")
    url_input = st.text_input(
        "Enter webpage URL:",
        placeholder="https://agritech.tnau.ac.in/agricultural_engineering/agriengg_govt_schemes.html#scheme1",
    )
    json_filename = st.text_input("Local JSON filename:", value="scraped_data.json")

    if st.button("Create JSON File"):
        if not url_input.strip():
            st.warning("Please enter a valid URL first.")
        else:
            with st.spinner("Fetching URL and creating local JSON file..."):
                try:
                    output_path, count = url_to_json(
                        url_input.strip(),
                        output_path=json_filename.strip(),
                    )
                    st.session_state.json_ready = True
                    st.session_state.json_path = output_path
                    st.session_state.json_count = count
                except Exception as e:
                    st.session_state.json_ready = False
                    st.error(f"Error creating JSON file: {e}")

    if (
        st.session_state.json_ready
        and st.session_state.json_path
        and os.path.exists(st.session_state.json_path)
    ):
        st.success(
            f"JSON file is created! Saved **{st.session_state.json_count}** records to `{st.session_state.json_path}`."
        )

    if st.button(
        "Store JSON Data into Neo4j Aura",
        type="primary",
        disabled=not st.session_state.json_ready,
    ):
        with st.spinner("Loading JSON file into Neo4j Aura..."):
            try:
                count = load_json_to_neo4j(
                    st.session_state.json_path,
                    clear_existing=clear_existing,
                )
                st.success(
                    f"Successfully stored **{count}** entries from `{st.session_state.json_path}` into Neo4j Aura!"
                )
            except Exception as e:
                st.error(f"Failed to store JSON into Neo4j Aura: {e}")

# ──────────────────────────────────────────
# TAB 3: Query Data from Neo4j Aura
# ──────────────────────────────────────────
with tab_query:
    st.subheader("Search & View Knowledge Graph Data")
    col1, col2, col3 = st.columns([2, 2, 1])

    with col1:
        keyword_input = st.text_input(
            "Keyword (optional):",
            placeholder="e.g., subsidy, Python, scheme",
        )
    with col2:
        source_input = st.text_input(
            "Source filter (optional):",
            placeholder="e.g., agritech.tnau.ac.in or FAQ.txt",
        )
    with col3:
        limit_input = st.number_input("Max results:", min_value=1, max_value=200, value=50)

    if st.button("Query Neo4j", type="primary"):
        with st.spinner("Querying Neo4j Aura..."):
            try:
                results = query_neo4j(
                    keyword=keyword_input,
                    source_filter=source_input,
                    limit=int(limit_input),
                )
                if results:
                    st.success(f"Found **{len(results)}** matching record(s).")
                    st.dataframe(results, use_container_width=True)
                else:
                    st.info("No matching records found in Neo4j Aura.")
            except Exception as e:
                st.error(f"Failed to query Neo4j Aura: {e}")