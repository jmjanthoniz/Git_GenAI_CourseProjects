import os
import sys
import json
import re
import certifi
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from neo4j import GraphDatabase

# Fix SSL certificate verification on Windows (same as teacher's code)
if sys.platform == "win32":
    os.environ.setdefault("SSL_CERT_FILE", certifi.where())

# Load environment variables from .env
load_dotenv()

NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")


def get_driver():
    """Creates and verifies a connection to Neo4j Aura."""
    if not all([NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD]):
        raise ValueError("Missing Neo4j credentials in your .env file.")
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD))
    driver.verify_connectivity()
    return driver


def extract_topic(question: str) -> str:
    """Extracts a short topic name from a question (matches teacher's logic)."""
    topic = question.strip()
    for prefix in ["What is an ", "What is a ", "What is "]:
        if topic.startswith(prefix):
            topic = topic[len(prefix):]
            break
    return topic.rstrip("?").strip()[:80]


def parse_txt_content(content: str, source_name: str = "uploaded_file") -> list[dict]:
    """
    Parses text content into a list of dicts.
    Supports:
      1) Q: / A: FAQ format (from teacher's sample)
      2) General paragraphs if no Q:/A: tags are found
    """
    entries = []
    if "Q: " in content and "A: " in content:
        blocks = content.split("Q: ")
        for block in blocks:
            block = block.strip()
            if not block or "A: " not in block:
                continue
            question, answer = block.split("A: ", 1)
            entries.append({
                "topic": extract_topic(question.strip()),
                "question": question.strip(),
                "answer": answer.strip(),
                "source": source_name,
            })
    else:
        # Fallback for general text files: split by non-empty paragraphs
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
    Fetches a webpage, extracts its title and paragraph text,
    and saves it to a local JSON file.
    Returns (file_path, record_count).
    """
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(url, headers=headers, timeout=15)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    title = soup.title.string.strip() if soup.title and soup.title.string else url

    # Remove script/style elements for cleaner text
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    paragraphs = []
    for p in soup.find_all(["h1", "h2", "h3", "p"]):
        text = p.get_text(" ", strip=True)
        if len(text) > 30:  # Filter out tiny menu/nav snippets
            paragraphs.append(text)

    data = []
    for i, text in enumerate(paragraphs, start=1):
        data.append({
            "topic": title[:80],
            "question": f"{title[:50]} - Segment {i}",
            "answer": text,
            "source": url,
        })

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    return output_path, len(data)


def push_entries_to_neo4j(entries: list[dict], clear_existing: bool = False) -> int:
    """
    Pushes a list of structured dicts into Neo4j Aura using:
      (Topic) -[:HAS_FAQ]-> (FAQ) -[:HAS_ANSWER]-> (Answer)
    """
    if not entries:
        return 0

    driver = get_driver()
    try:
        with driver.session() as session:
            if clear_existing:
                session.run("MATCH (n) DETACH DELETE n")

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


def load_json_to_neo4j(json_path: str, clear_existing: bool = False) -> int:
    """Reads a local JSON file and loads its entries into Neo4j Aura."""
    with open(json_path, "r", encoding="utf-8") as f:
        entries = json.load(f)
    return push_entries_to_neo4j(entries, clear_existing=clear_existing)



def query_neo4j(keyword: str = "", source_filter: str = "", limit: int = 50) -> list[dict]:
    """
    Queries the Neo4j Aura Knowledge Graph by optional keyword and source filter.
    Returns a list of dicts ready to display in Streamlit.
    """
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