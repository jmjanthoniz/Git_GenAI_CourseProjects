# Neo4j Aura Knowledge Graph Loader — Architecture & Setup

## 1. Prerequisites & Setup

1. **Create a `.env` file** in the project root with your Neo4j Aura credentials:
   ```env
   NEO4J_URI=neo4j+s://xxxxxxxx.databases.neo4j.io
   NEO4J_USERNAME=neo4j
   NEO4J_PASSWORD=your_password_here

Plain Text file upload - Flow A: Uploading One or More .txt Files
   [User uploads .txt file(s)]
         │
         ▼
  [app.py (Streamlit)]
         │  calls parse_txt_content()
         ▼
  [neo4j_loader.py] ──► Detects "Q:/A:" format or splits into paragraphs
         │  calls push_entries_to_neo4j()
         ▼
   [Neo4j Aura DB] ──► Creates (Topic)-[:HAS_FAQ]->(FAQ)-[:HAS_ANSWER]->(Answer)


   URL Upload - Flow B: Providing a URL → Local JSON → Neo4j Aura 

   [User enters URL & clicks "Create JSON File"]
         │
         ▼
  [neo4j_loader.py: url_to_json()]
         │  fetches HTML, cleans text, saves local .json file
         ▼
[Local File: scraped_data.json]
         │
         ▼
[UI displays "JSON file is created!" & enables "Store JSON Data into Neo4j Aura"]
         │
         ▼
  [neo4j_loader.py: load_json_to_neo4j()]
         │
         ▼
   [Neo4j Aura DB] ──► Creates (Topic)-[:HAS_FAQ]->(FAQ)-[:HAS_ANSWER]->(Answer)