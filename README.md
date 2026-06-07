# Graph RAG POC

A proof-of-concept implementation of Graph RAG (Retrieval-Augmented Generation) that uses knowledge graphs to enhance document understanding and question answering.

🎉 **NEW: Now supports FREE local LLMs via Ollama!** No API costs required! See [FREE_LLM_GUIDE.md](FREE_LLM_GUIDE.md)

## What is Graph RAG?

Graph RAG combines knowledge graphs with retrieval-augmented generation to provide more contextual and relationship-aware answers. Unlike traditional RAG which retrieves isolated document chunks, Graph RAG:

- **Extracts entities and relationships** from documents using LLMs
- **Builds a knowledge graph** connecting related concepts
- **Retrieves graph context** that includes entities, relationships, and connected documents
- **Generates answers** with deeper understanding of how concepts relate

## Features

- **Document Ingestion**: Load documents (TXT, PDF, DOCX) and automatically extract entities and relationships
- **Knowledge Graph**: Store and query structured knowledge using Neo4j
- **Graph RAG Query**: Answer questions using graph-based context retrieval
- **Visualization**: Interactive HTML visualizations of the knowledge graph
- **Evaluation**: Compare Graph RAG performance against traditional RAG
- **CLI Interface**: Easy-to-use command-line interface

## Architecture

```
┌─────────────────┐
│   Documents     │
│ (PDF/TXT/DOCX) │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Entity & Rel   │
│   Extraction    │◄──── Claude LLM
│  (LangChain)    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Knowledge     │
│     Graph       │
│    (Neo4j)      │
└────────┬────────┘
         │
    ┌────┴────┐
    │         │
    ▼         ▼
┌────────┐ ┌──────────┐
│ Query  │ │Visualize │
└────────┘ └──────────┘
    │
    ▼
┌─────────────────┐
│  Answer Gen     │◄──── Claude LLM
│  (LangChain)    │
└─────────────────┘
```

## LLM Provider Options

Choose your LLM provider based on your needs:

| Provider | Cost | Quality | Privacy | Setup |
|----------|------|---------|---------|-------|
| **Ollama** | **FREE** ✅ | Very good | 100% private | Medium ([Guide](OLLAMA_SETUP.md)) |
| **Anthropic** | Paid ($5 free) | Excellent | Sent to API | Easy |
| **OpenAI** | Paid ($5 free) | Excellent | Sent to API | Easy |

**Recommendation:** Start with **Ollama** (free, unlimited) for testing!

See [FREE_LLM_GUIDE.md](FREE_LLM_GUIDE.md) for detailed comparison and setup.

## Prerequisites

- Python 3.9+
- Neo4j Database (local or cloud instance)
- **One of:**
  - Ollama installed (FREE option) - [Setup Guide](OLLAMA_SETUP.md)
  - Anthropic API key (paid)
  - OpenAI API key (paid)

## Installation

### 1. Install Neo4j

**Option A: Docker (Recommended)**
```bash
docker run -d \
  --name neo4j \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/password123 \
  neo4j:latest
```

**Option B: Neo4j Desktop**
Download from https://neo4j.com/download/

**Option C: Neo4j AuraDB (Cloud)**
Sign up at https://neo4j.com/cloud/aura/

### 2. Clone and Setup

```bash
cd graph-rag-poc
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure Environment

Copy the example environment file and configure:

```bash
cp .env.example .env
```

Edit `.env`:

**For Ollama (FREE):**
```bash
LLM_PROVIDER=ollama
OLLAMA_MODEL=llama3.1

NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=password123
```

**For Anthropic (paid):**
```bash
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=your_api_key_here

NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=password123
```

**For OpenAI (paid):**
```bash
LLM_PROVIDER=openai
OPENAI_API_KEY=your_api_key_here

NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=password123
```

## Quick Start

### Using the CLI

```bash
# Check available LLM providers
python main.py providers

# Ingest documents
python main.py ingest data/my_document.pdf --clear

# Query the knowledge graph
python main.py query "What is the relationship between AI and machine learning?"

# Visualize the graph
python main.py visualize --output graph.html

# View statistics
python main.py stats

# Evaluate Graph RAG vs Traditional RAG
python main.py evaluate "What is deep learning?" "Who created GPT?"
```

### Using Python API

```python
from pathlib import Path
from src.graph_db import Neo4jGraphDB
from src.ingestion import GraphRAGIngestion
from src.query import GraphRAGQuery

# Initialize
with Neo4jGraphDB() as graph_db:
    # Ingest documents
    ingestion = GraphRAGIngestion(graph_db=graph_db)
    ingestion.ingest_document(Path("data/my_doc.pdf"))

    # Query
    rag = GraphRAGQuery(graph_db=graph_db)
    result = rag.query("What are the main concepts in this document?")
    print(result["answer"])
```

## Usage Examples

### 1. Basic Workflow

```bash
# Clear database and ingest a directory of documents
python main.py ingest ./documents --clear

# Ask questions
python main.py query "What are the main topics discussed?"
python main.py query "How are these concepts related?"

# Visualize the entire graph
python main.py visualize

# View stats
python main.py stats
```

### 2. Entity-Focused Visualization

```bash
# Visualize subgraph around a specific entity
python main.py visualize --entity "Artificial Intelligence" --output ai_graph.html
```

### 3. Evaluation and Comparison

```bash
# Compare Graph RAG vs Traditional RAG
python main.py evaluate \
  "What is machine learning?" \
  "Who are the key researchers in AI?" \
  "What are the applications of deep learning?"
```

### 4. Python Script Examples

See the `examples/` directory:

```bash
# Basic usage example
python examples/basic_usage.py

# Evaluation example
python examples/evaluation_example.py
```

## Project Structure

```
graph-rag-poc/
├── src/
│   ├── __init__.py
│   ├── config.py           # Configuration management
│   ├── graph_db.py         # Neo4j database utilities
│   ├── ingestion.py        # Document ingestion & entity extraction
│   ├── query.py            # Graph RAG and Traditional RAG query systems
│   ├── visualization.py    # Graph visualization
│   └── evaluation.py       # Evaluation metrics
├── examples/
│   ├── basic_usage.py      # Basic usage example
│   └── evaluation_example.py # Evaluation example
├── data/                   # Place your documents here
├── tests/                  # Unit tests
├── main.py                 # CLI interface
├── requirements.txt        # Python dependencies
├── .env.example           # Example environment variables
└── README.md              # This file
```

## How It Works

### 1. Document Ingestion

```python
# Documents are split into chunks
chunks = text_splitter.split_text(document_text)

# For each chunk, extract entities and relationships using Claude
extraction = claude.extract_entities_and_relationships(chunk)

# Store in Neo4j
for entity in extraction.entities:
    graph.create_entity(entity)

for relationship in extraction.relationships:
    graph.create_relationship(relationship)
```

### 2. Graph RAG Query

```python
# Extract entities from user question
entities = extract_entities_from_question("Who is Geoffrey Hinton?")

# Traverse knowledge graph to get context
context = graph.get_entity_context(entities)
# Returns: entity properties, relationships, connected entities, related document chunks

# Generate answer with graph context
answer = claude.generate_answer(question, graph_context)
```

### 3. Traditional RAG (for comparison)

```python
# Compute semantic similarity
embeddings = embed(question)
similar_chunks = find_similar_chunks(embeddings)

# Generate answer with chunk context only
answer = claude.generate_answer(question, similar_chunks)
```

## Configuration

Edit `src/config.py` or use environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `LLM_PROVIDER` | LLM provider (ollama, anthropic, openai) | `ollama` |
| `OLLAMA_MODEL` | Ollama model name | `llama3.1` |
| `OLLAMA_BASE_URL` | Ollama server URL | `http://localhost:11434` |
| `ANTHROPIC_API_KEY` | Claude API key (if using Anthropic) | Optional |
| `CLAUDE_MODEL` | Claude model to use | `claude-3-5-sonnet-20241022` |
| `OPENAI_API_KEY` | OpenAI API key (if using OpenAI) | Optional |
| `OPENAI_MODEL` | OpenAI model to use | `gpt-4o-mini` |
| `NEO4J_URI` | Neo4j connection URI | `bolt://localhost:7687` |
| `NEO4J_USERNAME` | Neo4j username | `neo4j` |
| `NEO4J_PASSWORD` | Neo4j password | Required |
| `EMBEDDING_MODEL` | Sentence transformer model | `all-MiniLM-L6-v2` |
| `CHUNK_SIZE` | Text chunk size | `1000` |
| `CHUNK_OVERLAP` | Overlap between chunks | `200` |

## API Reference

### GraphRAGIngestion

```python
ingestion = GraphRAGIngestion(graph_db=graph_db)

# Ingest single document
stats = ingestion.ingest_document(Path("doc.pdf"))

# Ingest directory
stats = ingestion.ingest_directory(Path("./docs"))
```

### GraphRAGQuery

```python
rag = GraphRAGQuery(graph_db=graph_db)

result = rag.query(
    question="Your question here",
    max_hops=2,        # Graph traversal depth
    max_chunks=5,      # Max document chunks to retrieve
    verbose=True
)

# Result contains:
# - answer: Generated answer
# - entities_found: Entities identified in the query
# - num_chunks: Number of chunks retrieved
# - context: Full graph context used
```

### GraphVisualizer

```python
viz = GraphVisualizer(graph_db=graph_db)

# Full graph visualization
viz.visualize_interactive(output_path=Path("graph.html"), limit=100)

# Entity-focused subgraph
viz.visualize_entity_subgraph(
    entity_name="Machine Learning",
    max_hops=2
)

# Statistics report
print(viz.get_statistics_report())
```

### RAGEvaluator

```python
evaluator = RAGEvaluator(graph_db=graph_db)

# Evaluate single question
result = evaluator.evaluate_question("What is AI?")

# Evaluate multiple questions
results = evaluator.evaluate_questions([
    "What is machine learning?",
    "Who created AlphaGo?",
    "What are AI applications?"
])
```

## Performance Optimization

### For Large Documents

```python
# Increase chunk size to reduce number of chunks
ingestion = GraphRAGIngestion(
    graph_db=graph_db,
    chunk_size=2000,
    chunk_overlap=400
)
```

### For Faster Queries

```python
# Reduce graph traversal depth
result = rag.query(question, max_hops=1, max_chunks=3)
```

### For Better Accuracy

```python
# Use more context
result = rag.query(question, max_hops=3, max_chunks=10)
```

## Troubleshooting

### Neo4j Connection Issues

```python
# Test connection
from src.graph_db import Neo4jGraphDB

try:
    with Neo4jGraphDB() as db:
        print("Connected successfully!")
except Exception as e:
    print(f"Connection failed: {e}")
```

**Common solutions:**
- Verify Neo4j is running: `docker ps` or check Neo4j Desktop
- Check credentials in `.env`
- Ensure port 7687 is not blocked by firewall

### API Rate Limits

If you hit Anthropic API rate limits:
```python
# Add delays between requests
import time

for doc in documents:
    ingestion.ingest_document(doc)
    time.sleep(2)  # Wait 2 seconds between documents
```

### Memory Issues

For large knowledge graphs:
```python
# Limit visualization node count
viz.visualize_interactive(limit=50)

# Or visualize specific subgraphs
viz.visualize_entity_subgraph("Main Topic", max_hops=1)
```

## Evaluation Metrics

The system evaluates answers on four criteria (1-5 scale):

1. **Relevance**: How well does the answer address the question?
2. **Completeness**: Does it cover all aspects?
3. **Accuracy**: Is the information correct?
4. **Coherence**: Is it well-structured and clear?

Graph RAG typically outperforms traditional RAG on questions that require:
- Understanding relationships between concepts
- Multi-hop reasoning
- Entity-centric queries
- Connecting information across multiple document sections

## Advanced Usage

### Custom Entity Extraction

```python
# Override extraction prompt
from src.ingestion import EntityExtractor

extractor = EntityExtractor()
extractor.extraction_prompt = your_custom_prompt

ingestion = GraphRAGIngestion()
ingestion.entity_extractor = extractor
```

### Graph Algorithms

```python
# Run custom Cypher queries
with graph_db.driver.session() as session:
    result = session.run("""
        MATCH (a)-[r]->(b)
        WHERE a.name CONTAINS 'AI'
        RETURN a, r, b
    """)
```

## Contributing

This is a POC project. Feel free to:
- Add support for more document formats
- Implement additional graph algorithms
- Improve entity extraction prompts
- Add more evaluation metrics

## License

MIT License - feel free to use and modify for your needs.

## References

- [Microsoft GraphRAG](https://github.com/microsoft/graphrag)
- [LangChain Documentation](https://python.langchain.com/)
- [Neo4j Documentation](https://neo4j.com/docs/)
- [Anthropic Claude API](https://docs.anthropic.com/)

## Support

For issues or questions:
1. Check the troubleshooting section
2. Review the examples in `examples/`
3. Check Neo4j and LangChain documentation
4. Verify your `.env` configuration

## Next Steps

After getting started with this POC, consider:

1. **Add more sophisticated entity extraction** - Use few-shot examples or fine-tune prompts
2. **Implement graph algorithms** - PageRank, community detection, etc.
3. **Add vector embeddings to nodes** - Hybrid graph + vector search
4. **Scale to larger datasets** - Batch processing, async operations
5. **Add caching** - Cache LLM responses to reduce API costs
6. **Deploy to production** - Add API endpoints, authentication, monitoring

Happy graph building! 🚀
