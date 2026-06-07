#!/bin/bash

echo "=========================================="
echo "Graph RAG POC Setup"
echo "=========================================="
echo ""

# Check Python version
echo "Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Found Python $python_version"

# Create virtual environment
echo ""
echo "Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo ""
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Create .env file
if [ ! -f .env ]; then
    echo ""
    echo "Creating .env file..."
    cp .env.example .env
    echo "✓ Created .env file"
    echo ""
    echo "⚠️  IMPORTANT: Please edit .env and add your API keys!"
    echo ""
else
    echo ""
    echo ".env file already exists, skipping..."
fi

# Start Neo4j with Docker Compose
echo ""
read -p "Do you want to start Neo4j using Docker Compose? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]
then
    echo "Starting Neo4j..."
    docker-compose up -d
    echo ""
    echo "✓ Neo4j is starting..."
    echo "  - Web interface: http://localhost:7474"
    echo "  - Bolt connection: bolt://localhost:7687"
    echo "  - Username: neo4j"
    echo "  - Password: password123"
    echo ""
    echo "Waiting for Neo4j to be ready (this may take 30 seconds)..."
    sleep 30
fi

echo ""
echo "=========================================="
echo "Setup complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "1. Edit .env and add your ANTHROPIC_API_KEY"
echo "2. Activate the virtual environment: source venv/bin/activate"
echo "3. Run the example: python examples/basic_usage.py"
echo "4. Or use the CLI: python main.py --help"
echo ""
echo "Documentation: See README.md for full details"
echo "=========================================="
