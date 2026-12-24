import os
import streamlit as st
from neo4j_loader import (
    parse_txt_content,
    push_entries_to_neo4j,
    url_to_json,
    load_json_to_neo4j,
    query_neo4j,
    ask_with_llm,
)

# Configure Streamlit page title, icon, and wide layout
st.set_page_config(
    page_title="Neo4j Aura KG Loader & RAG Explorer",
    page_icon="🕸️",
    layout="wide",
)
st.title("🕸️ Neo4j Aura Knowledge Graph Loader & AI Explorer")
st.caption(
    "Upload `.txt` files or scrape a URL into JSON, replace Neo4j Aura with only the latest data, "
    "and ask questions powered by `gpt-4o-mini`."
)

# Initialize session state variables so Streamlit remembers JSON status across button clicks
if "json_ready" not in st.session_state:
    st.session_state.json_ready = False
if "json_path" not in st.session_state:
    st.session_state.json_path = None
if "json_count" not in st.session_state:
    st.session_state.json_count = 0

# Sidebar setting: enabled by default so old graph data is cleared before loading new data
clear_existing = st.sidebar.checkbox(
    "Clean Neo4j DB before loading (keep only latest data)",
    value=True,
)
st.sidebar.info(
    "Ensure your `.env` file contains `OPENAI_API_KEY`, `NEO4J_URI`, "
    "`NEO4J_USERNAME`, and `NEO4J_PASSWORD`."
)

# Create four tabs for the main workflow
tab_files, tab_url, tab_ask, tab_query = st.tabs([
    "📄 Upload Text File(s)",
    "🌐 Load from URL (JSON)",
    "🤖 Ask AI (gpt-4o-mini)",
    "🔍 Browse Neo4j Data",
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
        if st.button("Clean DB & Load Files into Neo4j Aura", type="primary"):
            # Read and parse each uploaded file into structured dicts
            all_entries = []
            for uf in uploaded_files:
                text = uf.read().decode("utf-8", errors="replace")
                all_entries.extend(parse_txt_content(text, source_name=uf.name))

            with st.spinner("Cleaning old data and loading new entries into Neo4j Aura..."):
                try:
                    count = push_entries_to_neo4j(
                        all_entries,
                        clear_existing=clear_existing,
                    )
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

    # Step 1: Scrape URL and save to a local JSON file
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
                    # Save state so the Neo4j load button becomes enabled
                    st.session_state.json_ready = True
                    st.session_state.json_path = output_path
                    st.session_state.json_count = count
                except Exception as e:
                    st.session_state.json_ready = False
                    st.error(f"Error creating JSON file: {e}")

    # Show confirmation message once the JSON file exists
    if (
        st.session_state.json_ready
        and st.session_state.json_path
        and os.path.exists(st.session_state.json_path)
    ):
        st.success(
            f"JSON file is created! Saved **{st.session_state.json_count}** records to `{st.session_state.json_path}`."
        )

    # Step 2: Load the generated JSON file into Neo4j (disabled until JSON is ready)
    if st.button(
        "Clean DB & Store JSON Data into Neo4j Aura",
        type="primary",
        disabled=not st.session_state.json_ready,
    ):
        with st.spinner("Cleaning old data and loading JSON into Neo4j Aura..."):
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
# TAB 3: Ask Questions with gpt-4o-mini RAG
# ──────────────────────────────────────────
with tab_ask:
    st.subheader("Ask questions based on your loaded Neo4j data")
    user_question = st.text_input(
        "Your question:",
        placeholder="e.g., What schemes or subsidies are available?",
    )

    if st.button("Ask gpt-4o-mini", type="primary"):
        if not user_question.strip():
            st.warning("Please enter a question first.")
        else:
            with st.spinner("Searching Neo4j Aura and generating answer with gpt-4o-mini..."):
                try:
                    # Call backend RAG pipeline to get answer + source context
                    answer, sources = ask_with_llm(user_question.strip())
                    st.markdown("### Answer")
                    st.write(answer)

                    # Expandable section showing exact Neo4j records sent to the LLM
                    with st.expander(f"Retrieved Graph Context ({len(sources)} record(s))"):
                        if sources:
                            st.dataframe(sources, use_container_width=True)
                        else:
                            st.info("No matching nodes were retrieved from Neo4j.")
                except Exception as e:
                    st.error(f"Error querying Neo4j / OpenAI: {e}")

# ──────────────────────────────────────────
# TAB 4: Browse Raw Data in Neo4j Aura
# ──────────────────────────────────────────
with tab_query:
    st.subheader("Search & View Raw Knowledge Graph Data")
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

    if st.button("Query Neo4j"):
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