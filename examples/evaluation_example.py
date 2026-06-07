"""Example showing how to evaluate Graph RAG vs Traditional RAG."""

from pathlib import Path

from src.evaluation import RAGEvaluator
from src.graph_db import Neo4jGraphDB
from src.ingestion import GraphRAGIngestion


def main():
    """Evaluate Graph RAG against Traditional RAG."""

    with Neo4jGraphDB() as graph_db:

        # Prepare sample data
        print("Preparing test data...")

        sample_doc = Path("data/ai_sample.txt")
        sample_doc.parent.mkdir(exist_ok=True)

        sample_doc.write_text("""
        The History of Artificial Intelligence

        Artificial Intelligence (AI) was founded as an academic discipline in 1956 at the
        Dartmouth Conference. The term was coined by John McCarthy, who organized the conference
        with Marvin Minsky, Claude Shannon, and Nathan Rochester.

        Early AI research focused on symbolic methods and problem solving. The field experienced
        several "AI winters" - periods of reduced funding and interest - in the 1970s and late 1980s.

        The modern era of AI began in the 2010s with the rise of deep learning. This was enabled by:
        - Increased computational power (GPUs)
        - Large datasets (ImageNet, etc.)
        - Algorithmic improvements (backpropagation, dropout, etc.)

        Key Milestones:
        - 1997: IBM's Deep Blue defeated world chess champion Garry Kasparov
        - 2011: IBM Watson won Jeopardy!
        - 2016: Google DeepMind's AlphaGo defeated Go champion Lee Sedol
        - 2022: ChatGPT was released by OpenAI

        Modern AI Applications:
        - Computer Vision: facial recognition, autonomous vehicles
        - Natural Language Processing: translation, chatbots, content generation
        - Recommendation Systems: Netflix, YouTube, Amazon
        - Healthcare: medical diagnosis, drug discovery
        - Robotics: manufacturing, warehouse automation

        Ethical Considerations:
        AI raises important ethical questions about bias, privacy, job displacement, and
        autonomous decision-making. Organizations like the Partnership on AI work to ensure
        AI is developed responsibly.
        """)

        # Ingest documents
        print("\nIngesting documents...")
        ingestion = GraphRAGIngestion(graph_db=graph_db)
        stats = ingestion.ingest_document(sample_doc)
        print(f"Ingested {stats['entities']} entities and {stats['relationships']} relationships")

        # Define evaluation questions
        questions = [
            "When was artificial intelligence founded and by whom?",
            "What were the key milestones in AI history?",
            "What enabled the modern era of AI in the 2010s?",
            "What are the main applications of modern AI?",
            "What ethical considerations does AI raise?",
        ]

        # Run evaluation
        print("\n" + "="*70)
        print("EVALUATING GRAPH RAG VS TRADITIONAL RAG")
        print("="*70)

        evaluator = RAGEvaluator(graph_db=graph_db)
        results = evaluator.evaluate_questions(questions, verbose=True)

        # Print detailed results
        print("\n" + "="*70)
        print("DETAILED RESULTS")
        print("="*70)

        for i, result in enumerate(results["individual_results"], 1):
            print(f"\nQuestion {i}: {result['question']}")
            print(f"Graph RAG Score: {result['graph_rag']['evaluation']['overall_score']:.2f}/5.0")
            print(f"Traditional RAG Score: {result['traditional_rag']['evaluation']['overall_score']:.2f}/5.0")

            # Print reasoning for scores
            print("\nGraph RAG Evaluation:")
            for metric in ["relevance", "completeness", "accuracy", "coherence"]:
                eval_data = result['graph_rag']['evaluation'][metric]
                print(f"  {metric.capitalize()}: {eval_data['score']}/5 - {eval_data['reason']}")

            print("\nTraditional RAG Evaluation:")
            for metric in ["relevance", "completeness", "accuracy", "coherence"]:
                eval_data = result['traditional_rag']['evaluation'][metric]
                print(f"  {metric.capitalize()}: {eval_data['score']}/5 - {eval_data['reason']}")

            print("-" * 70)


if __name__ == "__main__":
    main()
