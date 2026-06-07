# Quick Start Guide

Get up and running with Graph RAG in 5 minutes!

**🎉 NEW: FREE option available!** No API costs using Ollama. See Option A below.

## 1. Prerequisites

- Python 3.9+
- Docker (for Neo4j)
- **Choose one:**
  - **Option A: Ollama** (FREE, unlimited) - [Setup](OLLAMA_SETUP.md)
  - **Option B: Anthropic API** key (paid, $5 free credits)
  - **Option C: OpenAI API** key (paid, $5 free credits)

## 2. Installation

```bash
# Run the setup script
./setup.sh

# Or manually:
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## 3. Configure

Edit `.env` file:

**Option A: Ollama (FREE)**
```bash
# Install Ollama first: https://ollama.ai
# Then: ollama pull llama3.1

LLM_PROVIDER=ollama
OLLAMA_MODEL=llama3.1
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=password123
```

**Option B: Anthropic**
```bash
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-your-key-here
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=password123
```

**Option C: OpenAI**
```bash
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-your-key-here
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=password123
```

## 4. Start Neo4j

```bash
docker-compose up -d
```

Wait 30 seconds for Neo4j to start, then verify at http://localhost:7474

## 5. Run Example

```bash
# Activate virtual environment
source venv/bin/activate

# Run basic example
python examples/basic_usage.py
```

This will:
- Create a sample document about AI
- Extract entities and relationships
- Build a knowledge graph
- Answer questions using Graph RAG
- Generate an interactive visualization

## 6. Try the CLI

```bash
# Check LLM provider status
python main.py providers

# Ingest your own documents
python main.py ingest ./path/to/documents --clear

# Ask questions
python main.py query "What are the main topics?"

# Visualize the graph
python main.py visualize

# View statistics
python main.py stats
```

## Common Commands

```bash
# Clear and reimport
python main.py clear
python main.py ingest ./data --clear

# Query with custom settings
python main.py query "Your question?" --hops 3 --chunks 10

# Visualize specific entity
python main.py visualize --entity "Machine Learning"

# Evaluate performance
python main.py evaluate "Question 1" "Question 2"
```

## Troubleshooting

### Neo4j won't start
```bash
docker-compose logs neo4j
# Check if port 7687 is already in use
```

### Connection refused
```bash
# Wait for Neo4j to fully start (can take 30-60 seconds)
docker-compose ps
```

### API errors
- Verify ANTHROPIC_API_KEY is set correctly in .env
- Check API quota/limits

## Next Steps

1. Read the full [README.md](README.md) for detailed documentation
2. Check out [examples/evaluation_example.py](examples/evaluation_example.py)
3. Customize entity extraction prompts in `src/ingestion.py`
4. Try with your own documents!

## File Structure

```
graph-rag-poc/
├── main.py              ← CLI entry point
├── src/                 ← Core modules
│   ├── ingestion.py    ← Document processing
│   ├── query.py        ← Query system
│   ├── graph_db.py     ← Neo4j interface
│   └── visualization.py ← Graph viz
├── examples/            ← Usage examples
└── data/               ← Put your documents here
```

That's it! You're ready to build knowledge graphs! 🚀
