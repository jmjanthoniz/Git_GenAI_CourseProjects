"""FAISS + BM25 backend, imported by app.py."""
# Import regex for BM25 tokenization.
import re
# Import scores for rank fusion.
from collections import defaultdict
# Import FAISS vector search.
from langchain_community.vectorstores import FAISS
# Import OpenAI models.
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
# Import document and splitting helpers.
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
# Import BM25 keyword search.
from rank_bm25 import BM25Okapi
# Import structured response models.
from pydantic import BaseModel

# Define the relevance-grading response.
class Relevance(BaseModel):
    relevant: bool
    reason: str

# Define the evidence-sufficiency response.
class Sufficiency(BaseModel):
    sufficient: bool
    reason: str

# Build FAISS and BM25 from the same Markdown.
def build_rag(markdown):
    # Split Markdown into overlapping chunks.
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    # Attach a chunk ID to every source document.
    docs = [Document(page_content=t, metadata={'chunk_id': i})
            for i, t in enumerate(splitter.split_text(markdown))]
    # Reject empty documents.
    if not docs:
        raise ValueError('No readable text to index.')
    # Generate OpenAI embeddings and build FAISS.
    faiss = FAISS.from_documents(docs, OpenAIEmbeddings(model='text-embedding-3-small'))
    # Tokenize document text for BM25.
    tokens = [re.findall(r'\w+', d.page_content.casefold()) or ['empty'] for d in docs]
    # Build the keyword index.
    bm25 = BM25Okapi(tokens)
    # Return the in-memory indexes.
    return {'docs': docs, 'faiss': faiss, 'bm25': bm25}

# Retrieve and rank documents using the selected methods.
def _search(question, state, vector, keyword, fusion, k):
    # Prepare ranking lists.
    rankings = []
    # Search FAISS if enabled.
    if vector:
        rankings.append(state['faiss'].similarity_search(question, k=k))
    # Search BM25 if enabled.
    if keyword:
        # Extract words from the question.
        words = re.findall(r'\w+', question.casefold())
        # Calculate keyword scores.
        scores = state['bm25'].get_scores(words) if words else []
        # Sort by score.
        positions = sorted(range(len(scores)), key=lambda i: float(scores[i]), reverse=True)
        # Keep the best matches.
        rankings.append([state['docs'][i] for i in positions[:k] if scores[i] > 0])
    # Combine the rankings.
    totals = defaultdict(float)
    # Map IDs back to documents.
    lookup = {}
    # Calculate rank-based scores.
    for ranking in rankings:
        for rank, doc in enumerate(ranking, 1):
            # Identify the source chunk.
            chunk_id = doc.metadata['chunk_id']
            # Remember the document.
            lookup[chunk_id] = doc
            # Add a reciprocal rank score.
            totals[chunk_id] += 1 / ((60 if fusion else 0) + rank)
    # Return the best combined chunks.
    return [lookup[i] for i in sorted(totals, key=lambda i: -totals[i])[:k]]

# Retrieve with optional simplified Self-RAG and CRAG.
def retrieve_rag(question, state, vector=True, keyword=True, fusion=True,
                 self_rag=False, crag=False, k=4):
    # Create a chat model for optional checks.
    llm = ChatOpenAI(model='gpt-4o-mini', temperature=0)
    # Begin with the original question.
    query = question
    # Store accepted chunks.
    accepted = []
    # CRAG adds one local retry when enabled.
    for attempt in range(2 if crag else 1):
        # Retrieve chunks from the selected indexes.
        docs = _search(query, state, vector, keyword, fusion, k)
        # Optionally grade the relevance of each chunk.
        if self_rag:
            docs = [d for d in docs if llm.with_structured_output(Relevance).invoke(
                f'Is this text relevant? Question: {question}\nText: {d.page_content}').relevant]
        # Deduplicate accepted chunks.
        seen = {d.metadata['chunk_id'] for d in accepted}
        accepted.extend(d for d in docs if d.metadata['chunk_id'] not in seen)
        # Stop immediately if CRAG is disabled.
        if not crag:
            break
        # Check evidence sufficiency.
        evidence = '\n\n'.join(d.page_content for d in accepted[:k])
        quality = llm.with_structured_output(Sufficiency).invoke(
            f'Is this evidence sufficient to answer? Question: {question}\nEvidence: {evidence}')
        # Stop when sufficient or retries exhausted.
        if quality.sufficient or attempt == 1:
            break
        # Rewrite the question for the local retry.
        query = str(llm.invoke('Rewrite for local retrieval without adding facts: ' + question).content)
    # Return at most k evidence chunks.
    return accepted[:k]
