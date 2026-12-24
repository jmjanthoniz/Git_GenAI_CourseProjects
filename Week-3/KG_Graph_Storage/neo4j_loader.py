import os
import sys
import json
import re
from urllib.parse import urlparse

import certifi
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from neo4j import GraphDatabase
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate

# Fix SSL certificate verification on Windows.
# Windows Python often lacks updated CA certificates, causing Neo4j Aura TLS connections to fail.
if sys.platform == "win32":
    os.environ.setdefault("SSL_CERT_FILE", certifi.where())

# Load environment variables (API keys, Neo4j credentials) from the local .env file
load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")


# ─────────────────────────────────────────────────
# 1. Database Connection
# ─────────────────────────────────────────────────
def get_driver():
    """Creates and verifies a connection driver to Neo4j Aura."""
    # Ensure all required Neo4j credentials are set before connecting
    if not all([NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD]):
        raise ValueError("Missing Neo4j credentials in your .env file.")

    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD))
    # Verify that the database is reachable and credentials are valid
    driver.verify_connectivity()
    return driver


# ─────────────────────────────────────────────────
# 2. Text & URL Parsing Helpers
# ─────────────────────────────────────────────────
def extract_topic(question: str) -> str:
    """
    Extracts a concise topic name from a question.
    Example: 'What is Python?' -> 'Python'
    """
    topic = question.strip()
    for prefix in ["What is an ", "What is a ", "What is "]:
        if topic.startswith(prefix):
            topic = topic[len(prefix):]
            break
    # Remove trailing question marks and limit length for clean graph node names
    return topic.rstrip("?").strip()[:80]


def parse_txt_content(content: str, source_name: str = "uploaded_file") -> list[dict]:
    """
    Converts raw text file content into a list of structured dictionaries.
    Supports:
      1) 'Q: ' / 'A: ' FAQ format (same as the teacher's kg_rag.py)
      2) General plain text split by blank lines (paragraphs)
    """
    entries = []

    # Check if the file follows the Q:/A: FAQ format
    if "Q: " in content and "A: " in content:
        blocks = content.split("Q: ")
        for block in blocks:
            block = block.strip()
            if not block or "A: " not in block:
                continue
            # Split only on the first "A: " in case the answer itself contains "A: "
            question, answer = block.split("A: ", 1)
            entries.append({
                "topic": extract_topic(question.strip()),
                "question": question.strip(),
                "answer": answer.strip(),
                "source": source_name,
            })
    else:
        # Fallback for general text: split by one or more blank lines into paragraphs
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", content) if p.strip()]
        for i, para in enumerate(paragraphs, start=1):
            entries.append({
                "topic": source_name,
                "question": f"{source_name} - Section {i}",
                "answer": para,
                "source": source_name,
            })

    return entries


def url_to_json(url: str, output_path: str = "scraped_data.json") -> tuple[str, int]:
    """
    Fetches a webpage, extracts readable text (scoped to a #fragment anchor if present),
    and saves it to a local JSON file.
    Returns (file_path, record_count).
    """
    # Use a standard User-Agent header so websites don't block the request
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(url, headers=headers, timeout=15)
    response.raise_for_status()

    # Parse HTML and use the page title as the default topic
    soup = BeautifulSoup(response.text, "html.parser")
    title = soup.title.string.strip() if soup.title and soup.title.string else url

    # Remove non-content elements like JavaScript and CSS
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    # Check if the URL contains a #fragment (e.g., "...page.html#scheme1")
    parsed = urlparse(url)
    fragment = parsed.fragment
    paragraphs = []

    if fragment:
        # Look for an element matching the anchor ID or <a name="...">
        target = soup.find(id=fragment) or soup.find("a", attrs={"name": fragment})
        if target:
            container = target.find_parent(["div", "section", "table"]) or target
            paragraphs = [
                el.get_text(" ", strip=True)
                for el in container.find_all(["h1", "h2", "h3", "p", "li", "td"])
                if len(el.get_text(" ", strip=True)) > 20
            ]

    # Fallback: if no fragment was provided or anchor wasn't found, scrape the full page
    if not paragraphs:
        for el in soup.find_all(["h1", "h2", "h3", "p"]):
            text = el.get_text(" ", strip=True)
            if len(text) > 30:  # Skip tiny navigation/menu labels
                paragraphs.append(text)

    # Format extracted text into the same dictionary structure used by Neo4j loader
    data = []
    for i, text in enumerate(paragraphs, start=1):
        data.append({
            "topic": title[:80],
            "question": f"{title[:50]} - Segment {i}",
            "answer": text,
            "source": url,
        })

    # Save structured records to a local JSON file
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    return output_path, len(data)


# ─────────────────────────────────────────────────
# 3. Neo4j Aura Write Operations
# ─────────────────────────────────────────────────
def clear_graph(driver=None):
    """Deletes all existing nodes and relationships in Neo4j Aura for a clean reload."""
    own_driver = False
    if driver is None:
        driver = get_driver()
        own_driver = True
    try:
        with driver.session() as session:
            # DETACH DELETE removes nodes along with all connected relationships
            session.run("MATCH (n) DETACH DELETE n")
    finally:
        if own_driver:
            driver.close()


def push_entries_to_neo4j(entries: list[dict], clear_existing: bool = True) -> int:
    """
    Cleans the Neo4j DB by default (clear_existing=True) so only the latest data
    exists, then creates:
      (Topic) -[:HAS_FAQ]-> (FAQ) -[:HAS_ANSWER]-> (Answer)
    """
    if not entries:
        return 0

    driver = get_driver()
    try:
        # Remove old graph data if requested
        if clear_existing:
            clear_graph(driver)

        with driver.session() as session:
            # MERGE avoids duplicate Topic nodes; CREATE adds new FAQ and Answer nodes
            cypher = """
                MERGE (t:Topic {name: $topic})
                CREATE (q:FAQ {question: $question, source: $source})
                CREATE (a:Answer {text: $answer})
                CREATE (t)-[:HAS_FAQ]->(q)
                CREATE (q)-[:HAS_ANSWER]->(a)
            """
            for item in entries:
                session.run(
                    cypher,
                    topic=item.get("topic", "General"),
                    question=item.get("question", "No title"),
                    answer=item.get("answer", ""),
                    source=item.get("source", "unknown"),
                )
        return len(entries)
    finally:
        driver.close()


def load_json_to_neo4j(json_path: str, clear_existing: bool = True) -> int:
    """Reads a local JSON file and loads its records into Neo4j Aura."""
    with open(json_path, "r", encoding="utf-8") as f:
        entries = json.load(f)
    return push_entries_to_neo4j(entries, clear_existing=clear_existing)


# ─────────────────────────────────────────────────
# 4. Neo4j Aura Read / Query Operations
# ─────────────────────────────────────────────────
def query_neo4j(keyword: str = "", source_filter: str = "", limit: int = 50) -> list[dict]:
    """Queries Neo4j Aura with optional keyword and source filters (case-insensitive)."""
    driver = get_driver()
    try:
        with driver.session() as session:
            cypher = """
                MATCH (t:Topic)-[:HAS_FAQ]->(q:FAQ)-[:HAS_ANSWER]->(a:Answer)
                WHERE ($keyword = "" OR toLower(t.name) CONTAINS toLower($keyword)
                                     OR toLower(q.question) CONTAINS toLower($keyword)
                                     OR toLower(a.text) CONTAINS toLower($keyword))
                  AND ($source = "" OR toLower(q.source) CONTAINS toLower($source))
                RETURN t.name AS Topic,
                       q.question AS Question,
                       a.text AS Answer,
                       q.source AS Source
                LIMIT $limit
            """
            records = session.run(
                cypher,
                keyword=keyword.strip(),
                source=source_filter.strip(),
                limit=limit,
            )
            return [dict(record) for record in records]
    finally:
        driver.close()


# ─────────────────────────────────────────────────
# 5. RAG Pipeline (Graph Retrieval + gpt-4o-mini)
# ─────────────────────────────────────────────────
def search_graph_for_rag(user_query: str, max_results: int = 10) -> list[dict]:
    """
    Extracts keywords from the user's question and searches Neo4j for matching nodes.
    """
    # Ignore common filler words so we only search meaningful terms
    stop_words = {
        "what", "is", "a", "an", "the", "how", "does", "do", "can",
        "tell", "me", "about", "explain", "define", "i", "want",
        "to", "know", "of", "in", "for", "and", "or", "it", "are",
    }
    words = re.findall(r"\w+", user_query.lower())
    keywords = [w for w in words if w not in stop_words and len(w) > 1]

    # Fallback if all words were filtered out
    if not keywords:
        keywords = [w for w in words if len(w) > 2]

    driver = get_driver()
    results = []
    try:
        with driver.session() as session:
            for keyword in keywords:
                cypher = """
                    MATCH (t:Topic)-[:HAS_FAQ]->(q:FAQ)-[:HAS_ANSWER]->(a:Answer)
                    WHERE toLower(q.question) CONTAINS toLower($keyword)
                       OR toLower(t.name) CONTAINS toLower($keyword)
                       OR toLower(a.text) CONTAINS toLower($keyword)
                    RETURN t.name AS topic,
                           q.question AS question,
                           a.text AS answer,
                           q.source AS source
                    LIMIT $max_results
                """
                records = session.run(cypher, keyword=keyword, max_results=max_results)
                for record in records:
                    entry = {
                        "topic": record["topic"],
                        "question": record["question"],
                        "answer": record["answer"],
                        "source": record["source"],
                    }
                    # Avoid adding duplicate entries
                    if entry not in results:
                        results.append(entry)
    finally:
        driver.close()

    return results[:max_results]


def ask_with_llm(user_question: str) -> tuple[str, list[dict]]:
    """
    Full RAG pipeline using gpt-4o-mini:
      1. Retrieve relevant records from Neo4j Aura
      2. Format records into a context prompt
      3. Send context + question to gpt-4o-mini via LangChain
    Returns (llm_answer_text, retrieved_entries).
    """
    if not OPENAI_API_KEY:
        raise ValueError("Missing OPENAI_API_KEY in your .env file.")

    # Step A: Retrieve matching graph nodes
    results = search_graph_for_rag(user_question)

    # Step B: Format retrieved records into readable text for the LLM
    if results:
        context_parts = [
            f"Topic: {r['topic']}\nQuestion: {r['question']}\nAnswer: {r['answer']}"
            for r in results
        ]
        context = "\n\n".join(context_parts)
    else:
        context = "(No relevant information found in the Knowledge Graph)"

    # Step C: Initialize OpenAI model (temperature=0 for factual, consistent answers)
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0,
        openai_api_key=OPENAI_API_KEY,
    )

    # Step D: Prompt template restricting the LLM to only use Neo4j context
    prompt = PromptTemplate(
        input_variables=["context", "question"],
        template="""You are a helpful assistant that answers questions using
ONLY the context provided from a Neo4j Knowledge Graph.

=== Knowledge Graph Context ===
{context}
================================

User Question: {question}

Instructions:
- Answer based ONLY on the context above.
- If the context is empty or doesn't contain relevant info, say:
  "I don't have information about that in my knowledge graph."
- Keep the answer clear and concise.
- If multiple topics are relevant, mention all of them.

Answer:""",
    )

    # Step E: Run the LangChain pipeline (Prompt -> LLM)
    chain = prompt | llm
    response = chain.invoke({"context": context, "question": user_question})
    return response.content, results