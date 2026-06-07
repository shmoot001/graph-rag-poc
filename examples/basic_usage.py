"""Basic usage example for Graph RAG POC."""

from pathlib import Path

from src.graph_db import Neo4jGraphDB
from src.ingestion import GraphRAGIngestion
from src.query import GraphRAGQuery
from src.visualization import GraphVisualizer


def main():
    """Basic Graph RAG workflow."""

    # Initialize Neo4j connection
    with Neo4jGraphDB() as graph_db:

        # 1. Clear database (optional)
        print("Clearing database...")
        graph_db.clear_database()

        # 2. Ingest documents
        print("\nIngesting documents...")
        ingestion = GraphRAGIngestion(graph_db=graph_db)

        # Create sample document
        sample_doc = Path("data/sample.txt")
        sample_doc.parent.mkdir(exist_ok=True)

        sample_doc.write_text("""
        Artificial Intelligence and Machine Learning

        Artificial Intelligence (AI) is a branch of computer science that aims to create
        intelligent machines. Machine Learning (ML) is a subset of AI that focuses on
        enabling machines to learn from data without explicit programming.

        Deep Learning is a specialized form of Machine Learning that uses neural networks
        with multiple layers. It has been particularly successful in areas like computer
        vision and natural language processing.

        Key Researchers:
        - Geoffrey Hinton is known as the "Godfather of Deep Learning"
        - Yann LeCun developed convolutional neural networks
        - Andrew Ng is a prominent AI researcher and educator

        OpenAI is an AI research organization that created GPT models.
        Google DeepMind developed AlphaGo, which defeated the world champion at Go.
        """)

        # Ingest the document
        stats = ingestion.ingest_document(sample_doc)
        print(f"Ingested {stats['chunks']} chunks, {stats['entities']} entities")

        # 3. Query the knowledge graph
        print("\n" + "="*60)
        print("QUERYING THE KNOWLEDGE GRAPH")
        print("="*60)

        rag = GraphRAGQuery(graph_db=graph_db)

        questions = [
            "Who is Geoffrey Hinton and what is he known for?",
            "What is the relationship between AI and Machine Learning?",
            "What organizations are mentioned and what did they create?",
        ]

        for question in questions:
            print(f"\n{'-'*60}")
            result = rag.query(question, verbose=True)
            print(f"{'-'*60}\n")

        # 4. Visualize the graph
        print("\nGenerating visualization...")
        visualizer = GraphVisualizer(graph_db=graph_db)

        # Create interactive visualization
        viz_path = visualizer.visualize_interactive(limit=50)
        print(f"Visualization saved to: {viz_path}")

        # Print statistics
        print(visualizer.get_statistics_report())


if __name__ == "__main__":
    main()
