# Using Ollama (FREE Local LLM)

This guide shows you how to use **Ollama** with Graph RAG - a completely FREE option that runs locally on your machine!

## Why Ollama?

- ✅ **100% FREE** - No API costs
- ✅ **Private** - All data stays on your machine
- ✅ **Fast** - No network latency
- ✅ **Unlimited usage** - No rate limits
- ✅ **Open source models** - Llama, Mistral, Gemma, and more

## Installation

### 1. Install Ollama

**Linux:**
```bash
curl -fsSL https://ollama.ai/install.sh | sh
```

**macOS:**
```bash
brew install ollama
# Or download from https://ollama.ai/download
```

**Windows:**
Download and install from https://ollama.ai/download

### 2. Start Ollama Service

Ollama runs as a service on your machine.

**Linux/macOS:**
```bash
# Ollama should start automatically
# If not, run:
ollama serve
```

**Windows:**
Ollama runs automatically after installation.

### 3. Download a Model

Choose a model based on your hardware:

**For most users (8GB+ RAM):**
```bash
ollama pull llama3.1
```

**For powerful machines (16GB+ RAM, better GPU):**
```bash
ollama pull llama3.1:70b  # Larger, more capable
```

**For lower-end machines (4-8GB RAM):**
```bash
ollama pull mistral  # Smaller, still good quality
# Or
ollama pull phi3    # Very small, fast
```

### 4. Test Ollama

```bash
# Test that Ollama is working
ollama run llama3.1 "Hello, how are you?"
```

If you see a response, Ollama is working! 🎉

## Configure Graph RAG to Use Ollama

### 1. Update .env File

```bash
cd graph-rag-poc
cp .env.example .env
```

Edit `.env`:
```bash
# Set LLM provider to Ollama
LLM_PROVIDER=ollama

# Configure Ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1

# Neo4j settings (still needed)
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=password123

# No API keys needed for Ollama! 🎉
```

### 2. Start Neo4j

```bash
docker-compose up -d
```

### 3. Run Graph RAG

```bash
source venv/bin/activate
python main.py ingest ./data --clear
python main.py query "What are the main topics?"
```

## Available Ollama Models

### Recommended for Graph RAG:

| Model | Size | RAM Needed | Best For |
|-------|------|------------|----------|
| **llama3.1** | 4.7GB | 8GB+ | General use (RECOMMENDED) |
| llama3.1:70b | 40GB | 64GB+ | Maximum quality |
| mistral | 4.1GB | 8GB+ | Fast, efficient |
| phi3 | 2.3GB | 4GB+ | Low resource machines |
| codellama | 3.8GB | 8GB+ | Code-heavy documents |
| gemma:7b | 5.0GB | 8GB+ | Google's model |

### See All Models:
https://ollama.ai/library

### Download Any Model:
```bash
ollama pull <model-name>
```

## Performance Comparison

### Ollama (Local)
- **Cost**: FREE ✅
- **Speed**: Fast (depends on your hardware)
- **Quality**: Very good (depends on model size)
- **Privacy**: 100% private ✅
- **Limits**: None ✅

### Claude (Anthropic)
- **Cost**: ~$0.01-0.15 per document
- **Speed**: Fast (network dependent)
- **Quality**: Excellent
- **Privacy**: Data sent to Anthropic
- **Limits**: Rate limits apply

### OpenAI (GPT)
- **Cost**: ~$0.01-0.10 per document
- **Speed**: Fast (network dependent)
- **Quality**: Excellent
- **Privacy**: Data sent to OpenAI
- **Limits**: Rate limits apply

## Switching Between Providers

You can easily switch between LLM providers:

```bash
# Use Ollama (free)
LLM_PROVIDER=ollama

# Use Claude (paid)
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-...

# Use OpenAI (paid)
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
```

Just update `.env` and restart!

## Hardware Requirements

### Minimum:
- **CPU**: 4 cores
- **RAM**: 8GB (for llama3.1)
- **Storage**: 10GB free space
- **GPU**: Not required (but speeds things up)

### Recommended:
- **CPU**: 8+ cores
- **RAM**: 16GB+
- **Storage**: 20GB+ free space
- **GPU**: NVIDIA GPU with 8GB+ VRAM (optional, for faster inference)

### For GPU Acceleration:

**NVIDIA GPU (CUDA):**
Ollama automatically uses your GPU if available.

**Apple Silicon (M1/M2/M3):**
Ollama automatically uses Metal for GPU acceleration.

**AMD GPU (ROCm):**
Supported on Linux. See Ollama docs.

## Troubleshooting

### "Connection refused" Error

**Make sure Ollama is running:**
```bash
# Check if Ollama is running
curl http://localhost:11434
# Should return: "Ollama is running"

# If not, start it:
ollama serve
```

### Model Not Found

```bash
# List installed models
ollama list

# Pull the model you need
ollama pull llama3.1
```

### Slow Performance

1. **Use a smaller model:**
   ```bash
   ollama pull mistral  # Smaller than llama3.1
   ```

2. **Check GPU usage:**
   ```bash
   # If you have NVIDIA GPU
   nvidia-smi
   ```

3. **Increase context window in Ollama:**
   ```bash
   # Edit OLLAMA_NUM_CTX environment variable
   export OLLAMA_NUM_CTX=4096
   ```

### Out of Memory

1. Use a smaller model (phi3, mistral)
2. Close other applications
3. Reduce chunk size in `.env`:
   ```bash
   CHUNK_SIZE=500
   ```

## Check Provider Status

```bash
# Check which providers are available
python << EOF
from src.llm_factory import print_provider_status
print_provider_status()
EOF
```

## Example: Complete Setup

```bash
# 1. Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# 2. Download model
ollama pull llama3.1

# 3. Configure Graph RAG
cd graph-rag-poc
cp .env.example .env
# Edit .env to set LLM_PROVIDER=ollama

# 4. Start Neo4j
docker-compose up -d

# 5. Install dependencies
source venv/bin/activate
pip install -r requirements.txt

# 6. Run!
python main.py ingest ./data --clear
python main.py query "What are the main concepts?"
```

## Advanced Configuration

### Custom Ollama Port

If Ollama runs on a different port:
```bash
OLLAMA_BASE_URL=http://localhost:8080
```

### Multiple Models

Switch models easily:
```bash
# Use Llama for most tasks
OLLAMA_MODEL=llama3.1

# Switch to CodeLlama for code documents
OLLAMA_MODEL=codellama
```

### Temperature Control

The code uses `temperature=0` for deterministic results. To change:

Edit `src/llm_factory.py` line 27:
```python
return get_llm(provider=provider, temperature=0.7)  # More creative
```

## Quality Tips

For best results with Ollama:

1. **Use larger models** if you have RAM:
   ```bash
   ollama pull llama3.1:70b
   ```

2. **Increase context window**:
   ```bash
   export OLLAMA_NUM_CTX=8192
   ```

3. **Use specific models for specific tasks**:
   - CodeLlama for code
   - Mistral for general text
   - Llama3.1 for balanced performance

## Comparison: Ollama vs Paid APIs

| Feature | Ollama | Claude | OpenAI |
|---------|--------|--------|--------|
| **Cost** | FREE | $3-15/M tokens | $0.15-60/M tokens |
| **Privacy** | 100% private | Sent to API | Sent to API |
| **Speed** | Hardware dependent | Fast | Fast |
| **Quality** | Very good | Excellent | Excellent |
| **Setup** | Requires install | API key only | API key only |
| **Offline** | Yes ✅ | No | No |
| **Rate limits** | None | Yes | Yes |

## FAQ

**Q: Is Ollama really free?**
A: Yes! 100% free, open source, runs locally.

**Q: Do I need a GPU?**
A: No, but it helps. Ollama works fine on CPU.

**Q: Can I use Ollama and Claude together?**
A: Yes! Switch providers in `.env` anytime.

**Q: Which model is best?**
A: For most users: `llama3.1`. For better quality (if you have RAM): `llama3.1:70b`.

**Q: How much does it cost to run locally?**
A: Only electricity costs. No API fees!

**Q: Is the quality as good as Claude/GPT?**
A: Very close! Especially llama3.1:70b. For a POC, it's excellent.

**Q: Can I use this in production?**
A: Yes! Many companies use Ollama for privacy/cost reasons.

## Next Steps

1. Try different models and compare results
2. Experiment with smaller models if RAM is limited
3. Consider Claude/OpenAI for production if you need absolute best quality
4. But for POC, testing, and learning: Ollama is perfect! 🎉

## Resources

- **Ollama Website**: https://ollama.ai
- **Model Library**: https://ollama.ai/library
- **GitHub**: https://github.com/ollama/ollama
- **Documentation**: https://github.com/ollama/ollama/blob/main/docs/README.md

---

Happy local LLM usage! No API costs, no worries! 🚀
