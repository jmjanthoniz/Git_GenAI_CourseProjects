#ip install langchain langchain-community
#pip install langchain-huggingface sentence-transformers
#pip install langchain-openai
#pip install faiss-cpu
#pip install langchain-huggingface sentence-transformers faiss-cpu
#pip install langchain langchain-openai


import os # Embeddings
import numpy as np #Embeddings
from langchain_community.document_loaders import TextLoader # Data Ingestion
from langchain_text_splitters import RecursiveCharacterTextSplitter # Text Splitters
from langchain_huggingface import HuggingFaceEmbeddings # Embeddings & Vector Stores & Retrievers
from langchain_openai import OpenAIEmbeddings # Embeddings
from dotenv import load_dotenv # Embeddings
from langchain_community.vectorstores import FAISS
from tenacity import retry_never # Vector Stores and Retrievers


from langchain_openai import ChatOpenAI #Chains
from langchain_core.prompts import ChatPromptTemplate #Chains
from langchain_core.output_parsers import StrOutputParser #Chains


#Example for Data Ingestion using LangChain Document Loaders 
'''
# Create a sample file to load
text = """LangChain is a framework for building AI apps.
It helps connect language models with your own data.
RAG means Retrieval-Augmented Generation."""

with open("sample.txt", "w") as f:
    f.write(text)

print("sample.txt file created!")


loader = TextLoader("sample.txt")
documents = loader.load()

print("Number of documents:", len(documents))
print("Content:")
print(documents[0].page_content)
'''
# END: Example for Data Ingestion using LangChain Document Loaders

# Example for Text Splitters using LangChain 
'''
long_text = """Python is a programming language. It is easy to learn.
Streamlit is used to build web apps. LangChain helps build AI apps.
RAG combines search with AI models. Embeddings turn text into numbers.
Vector stores save those numbers. Retrievers find the best matches."""

print("Total characters:", len(long_text))

print ("=============================================")
splitter = RecursiveCharacterTextSplitter(
    chunk_size=80,      # each chunk is about 80 characters
    chunk_overlap=10    # 10 characters repeat between chunks
)

chunks = splitter.split_text(long_text)

print("Number of chunks:", len(chunks))
for i, chunk in enumerate(chunks):
    print(f"\nChunk {i+1}:")
    print(chunk)
'''
# End Example for Text Splitters using LangChain 

# Example for Embeddings using LangChain 
# A small, free, popular embedding model
'''
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

print("Embedding model is ready!")

load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")


# A small, cheap, high-quality OpenAI embedding model
openai_embeddings = OpenAIEmbeddings(model="text-embedding-3-small", api_key = api_key)

print("OpenAI embedding model is ready!")

print("==============================================")

text = "I love programming in Python."

vector = embeddings.embed_query(text)

print("How many numbers in this vector?", len(vector))
print("First 5 numbers:", vector[:5])


def similarity(a, b):
    a, b = np.array(a), np.array(b)
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

v1 = embeddings.embed_query("I like dogs")
v2 = embeddings.embed_query("I love puppies")
v3 = embeddings.embed_query("The car is fast")

print("dogs vs puppies (similar):", round(similarity(v1, v2), 2))
print("dogs vs car   (different):", round(similarity(v1, v3), 2))
'''
# END: Example for Embeddings using LangChain 

# Example for Vector Stores using LangChain 
'''
# Our small knowledge base (a list of sentences)
texts = [
    "Python is a programming language.",
    "Streamlit is used to build web apps.",
    "Dogs are friendly animals.",
    "Cats like to sleep a lot."
]

# Free, local embedding model
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
print("Ready!")

# Create a FAISS vector store from the texts and embeddings
vector_store = FAISS.from_texts(texts, embeddings)

print("All texts are stored in the vector store!")

query = "Tell me about pets"

results = vector_store.similarity_search(query, k=2)   # k=2 means top 2 matches

print("==============================================")

print("Top matches for:", query)
for r in results:
    print("-", r.page_content)

vector_store.save_local("my_store")

vector_store = FAISS.load_local("my_store", embeddings, allow_dangerous_deserialization=True)
'''
# END: Example for Vector Stores using LangChain 

# Example for Retriever using LangChain 
'''
texts = [
    "Python is a programming language used for AI.",
    "Streamlit is used to build web apps quickly.",
    "LangChain helps connect AI models with your data.",
    "Dogs are friendly and loyal animals."
]

embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
vector_store = FAISS.from_texts(texts, embeddings)

print("Vector store ready!")

texts = [
    "Python is a programming language used for AI.",
    "Streamlit is used to build web apps quickly.",
    "LangChain helps connect AI models with your data.",
    "Dogs are friendly and loyal animals."
]

embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
vector_store = FAISS.from_texts(texts, embeddings)

print("Vector store ready!")


# Ask a question and retrieve relevant documents

retriever = vector_store.as_retriever(search_kwargs={"k": 2})  # return top 2 results

print("Retriever is ready!")

question = "What is used to build web apps?"

results = retriever.invoke(question)

print("Question:", question)
print("\nRelevant information found:")
for r in results:
    print("-", r.page_content)
'''
# END: Example for Retriever using LangChain 

# 1. Prompt: a template with a blank {topic} to fill in
prompt = ChatPromptTemplate.from_template("Explain {topic} in one simple sentence.")

# 2. Model: the OpenAI chat model
model = ChatOpenAI(model="gpt-4o-mini")

# 3. Output parser: turn the model's reply into plain text
output_parser = StrOutputParser()

print("All three pieces are ready!")# Example for Chains using LangChain 


chain = prompt | model | output_parser

print("Chain is ready!")


answer = chain.invoke({"topic": "Python"})

print(answer)

tip_prompt = ChatPromptTemplate.from_template(
    "Give one short, friendly tip for a beginner learning {skill}."
)

tip_chain = tip_prompt | model | output_parser

print(tip_chain.invoke({"skill": "Python"}))

# END: Example for Chains using LangChain 