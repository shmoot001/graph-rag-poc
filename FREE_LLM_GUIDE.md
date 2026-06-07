# FREE LLM Options for Graph RAG

**Don't want to pay for API access?** You have FREE options!

## Option 1: Ollama (RECOMMENDED - 100% Free)

Run everything locally on your machine - no API costs!

### Quick Setup

```bash
# 1. Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# 2. Download a model
ollama pull llama3.1

# 3. Configure
echo "LLM_PROVIDER=ollama" >> .env

# 4. Use it!
python main.py ingest ./data --clear
python main.py query "Your question?"
```

**✅ Pros:**
- 100% FREE - no costs
- Private - data never leaves your machine
- No rate limits
- Works offline
- Multiple models available

**❌ Cons:**
- Requires 8GB+ RAM
- Slower than cloud APIs (depends on hardware)
- Need to install and run Ollama

**📖 Full Guide:** See [OLLAMA_SETUP.md](OLLAMA_SETUP.md)

---

## Option 2: OpenAI Free Tier

OpenAI offers **$5 in free credits** for new accounts.

### Setup

1. Sign up at https://platform.openai.com
2. Get your free $5 credits
3. Generate API key
4. Configure:

```bash
echo "LLM_PROVIDER=openai" >> .env
echo "OPENAI_API_KEY=sk-your-key-here" >> .env
```

**✅ Pros:**
- $5 free credits (enough for testing)
- Easy setup
- High quality
- Fast

**❌ Cons:**
- Need to add payment method (won't charge until credits used)
- Credits expire
- Free tier has rate limits

---

## Option 3: Anthropic Free Credits

Anthropic (Claude) offers **$5 in free credits** for new accounts.

### Setup

1. Sign up at https://console.anthropic.com
2. Get your free $5 credits
3. Generate API key
4. Configure:

```bash
echo "LLM_PROVIDER=anthropic" >> .env
echo "ANTHROPIC_API_KEY=sk-ant-your-key-here" >> .env
```

**✅ Pros:**
- $5 free credits
- Excellent quality
- Good for relationship extraction
- Fast

**❌ Cons:**
- Need to add payment method
- Credits expire after ~3 months
- Free tier has rate limits

---

## Comparison

| Option | Cost | Quality | Privacy | Setup Difficulty |
|--------|------|---------|---------|------------------|
| **Ollama** | FREE forever | Very good | 100% private | Medium (install required) |
| **OpenAI** | $5 free, then paid | Excellent | Sent to OpenAI | Easy |
| **Anthropic** | $5 free, then paid | Excellent | Sent to Anthropic | Easy |

---

## Recommendation

### For Learning/Testing:
**Use Ollama** - It's completely free and private!

### For Production POC:
**Use free credits** from OpenAI or Anthropic, then evaluate if the cost is worth it.

### For Enterprise:
Consider Ollama for privacy, or paid APIs for maximum quality.

---

## How Much Do Free Credits Get You?

### With $5 Free Credits:

**Ingestion:**
- ~30-50 documents (10 pages each)

**Queries:**
- ~500-1000 questions

**Evaluations:**
- ~100-200 full evaluations

### With Ollama (FREE):
- Unlimited documents ✅
- Unlimited queries ✅
- Unlimited everything ✅

---

## Switching Providers

You can easily switch between providers in `.env`:

```bash
# Try Ollama first (free)
LLM_PROVIDER=ollama

# If you want better quality, switch to OpenAI
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...

# Or use Anthropic
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-...
```

No code changes needed - just edit `.env` and restart!

---

## Check Provider Status

```bash
python << EOF
from src.llm_factory import print_provider_status
print_provider_status()
EOF
```

This shows which providers you have configured and ready to use.

---

## Next Steps

1. **Start with Ollama** (free, unlimited)
2. **Try the examples** with your own documents
3. **Evaluate results** - is quality good enough?
4. **If needed**, add free credits from OpenAI/Anthropic
5. **For production**, decide based on cost vs quality needs

---

## Full Setup Examples

### Ollama (Completely Free)

```bash
# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Get a model
ollama pull llama3.1

# Setup project
cd graph-rag-poc
cp .env.example .env

# Edit .env:
# LLM_PROVIDER=ollama
# (No API keys needed!)

# Start Neo4j
docker-compose up -d

# Run!
python main.py ingest ./data --clear
python main.py query "What are the main topics?"
```

### OpenAI (Free Credits)

```bash
# Get API key from https://platform.openai.com

# Setup project
cd graph-rag-poc
cp .env.example .env

# Edit .env:
# LLM_PROVIDER=openai
# OPENAI_API_KEY=sk-your-key

# Start Neo4j
docker-compose up -d

# Run!
python main.py ingest ./data --clear
python main.py query "What are the main topics?"
```

---

## Cost Calculator

### Ollama:
- **Per document**: FREE
- **Per query**: FREE
- **Total cost**: FREE ✅

### OpenAI (gpt-4o-mini):
- **Per document (~10 pages)**: ~$0.01-0.03
- **Per query**: ~$0.001-0.005
- **100 documents + 200 queries**: ~$2-4

### Anthropic (Claude Sonnet):
- **Per document (~10 pages)**: ~$0.05-0.15
- **Per query**: ~$0.01-0.03
- **100 documents + 200 queries**: ~$10-20

---

## FAQ

**Q: Is Ollama really free?**
A: Yes! 100% free, open source, no tricks.

**Q: Is Ollama quality good enough?**
A: For POC and testing: absolutely! For production: depends on your needs.

**Q: Can I start with Ollama and switch later?**
A: Yes! Just change `LLM_PROVIDER` in `.env`.

**Q: Do I need a powerful computer for Ollama?**
A: 8GB+ RAM recommended. Works on most modern laptops.

**Q: Are free credits really free?**
A: Yes! But you need to add payment method (won't charge until credits used).

**Q: Which is best for Graph RAG?**
A: All work well! Ollama for cost, Claude for quality, OpenAI for balance.

---

**Bottom Line:** Start with Ollama (free), test quality, upgrade if needed!

For detailed Ollama setup: [OLLAMA_SETUP.md](OLLAMA_SETUP.md)

For main documentation: [README.md](README.md)
