"""Evaluation metrics for comparing Graph RAG vs Traditional RAG."""

import time
from typing import Any, Dict, List, Optional

from langchain_core.prompts import ChatPromptTemplate
from rich.console import Console
from rich.table import Table

from src.config import settings
from src.graph_db import Neo4jGraphDB
from src.llm_factory import get_llm
from src.query import GraphRAGQuery, TraditionalRAG

console = Console()


class RAGEvaluator:
    """Evaluate and compare RAG systems."""

    def __init__(
        self,
        graph_db: Optional[Neo4jGraphDB] = None,
        provider: Optional[str] = None,
    ):
        """Initialize RAG evaluator.

        Args:
            graph_db: Neo4j graph database instance
            provider: LLM provider (ollama, anthropic, openai). If None, uses config setting.
        """
        self.graph_db = graph_db or Neo4jGraphDB()

        self.graph_rag = GraphRAGQuery(graph_db=self.graph_db, provider=provider)
        self.traditional_rag = TraditionalRAG(graph_db=self.graph_db, provider=provider)

        # LLM for evaluation
        self.eval_llm = get_llm(provider=provider, temperature=0)

        # Evaluation prompt
        self.eval_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert evaluator for question-answering systems.

Evaluate the given answer based on these criteria:
1. Relevance (1-5): How well does the answer address the question?
2. Completeness (1-5): Does the answer cover all aspects of the question?
3. Accuracy (1-5): Is the information correct based on the context?
4. Coherence (1-5): Is the answer well-structured and easy to understand?

Return ONLY a JSON object with scores and brief justifications:
{{
    "relevance": {{"score": <1-5>, "reason": "<brief explanation>"}},
    "completeness": {{"score": <1-5>, "reason": "<brief explanation>"}},
    "accuracy": {{"score": <1-5>, "reason": "<brief explanation>"}},
    "coherence": {{"score": <1-5>, "reason": "<brief explanation>"}},
    "overall_score": <average of the four scores>
}}"""),
            ("user", """Question: {question}

Answer to evaluate:
{answer}

Context that was provided:
{context}

Please evaluate this answer.""")
        ])

    def _evaluate_answer(
        self,
        question: str,
        answer: str,
        context: str,
    ) -> Dict[str, Any]:
        """Evaluate a single answer.

        Args:
            question: Original question
            answer: Generated answer
            context: Context provided to the system

        Returns:
            Evaluation scores and reasoning
        """
        try:
            chain = self.eval_prompt | self.eval_llm
            response = chain.invoke({
                "question": question,
                "answer": answer,
                "context": context,
            })

            content = response.content.strip()

            # Try to extract JSON from markdown code blocks if present
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()

            import json
            evaluation = json.loads(content)

            return evaluation

        except Exception as e:
            console.print(f"[red]Evaluation failed: {e}[/red]")
            return {
                "relevance": {"score": 0, "reason": "Evaluation failed"},
                "completeness": {"score": 0, "reason": "Evaluation failed"},
                "accuracy": {"score": 0, "reason": "Evaluation failed"},
                "coherence": {"score": 0, "reason": "Evaluation failed"},
                "overall_score": 0,
            }

    def evaluate_question(
        self,
        question: str,
        verbose: bool = True,
    ) -> Dict[str, Any]:
        """Evaluate both Graph RAG and Traditional RAG on a single question.

        Args:
            question: Question to evaluate
            verbose: Print detailed results

        Returns:
            Comparison results
        """
        if verbose:
            console.print(f"\n[bold cyan]Evaluating question:[/bold cyan] {question}")
            console.print("[yellow]Running Graph RAG...[/yellow]")

        # Graph RAG
        start_time = time.time()
        graph_result = self.graph_rag.query(question, verbose=False)
        graph_time = time.time() - start_time

        # Format graph context for evaluation
        graph_context = str(graph_result.get("context", ""))

        if verbose:
            console.print("[yellow]Running Traditional RAG...[/yellow]")

        # Traditional RAG
        start_time = time.time()
        trad_result = self.traditional_rag.query(question, verbose=False)
        trad_time = time.time() - start_time

        trad_context = "No structured context available"

        if verbose:
            console.print("[yellow]Evaluating answers...[/yellow]")

        # Evaluate both answers
        graph_eval = self._evaluate_answer(question, graph_result["answer"], graph_context)
        trad_eval = self._evaluate_answer(question, trad_result["answer"], trad_context)

        results = {
            "question": question,
            "graph_rag": {
                "answer": graph_result["answer"],
                "evaluation": graph_eval,
                "time": graph_time,
                "entities_found": graph_result.get("entities_found", []),
                "num_chunks": graph_result.get("num_chunks", 0),
            },
            "traditional_rag": {
                "answer": trad_result["answer"],
                "evaluation": trad_eval,
                "time": trad_time,
                "num_chunks": trad_result.get("num_chunks", 0),
            }
        }

        if verbose:
            self._print_comparison(results)

        return results

    def evaluate_questions(
        self,
        questions: List[str],
        verbose: bool = True,
    ) -> Dict[str, Any]:
        """Evaluate multiple questions.

        Args:
            questions: List of questions
            verbose: Print detailed results

        Returns:
            Aggregated evaluation results
        """
        all_results = []

        for i, question in enumerate(questions, 1):
            console.print(f"\n[bold]Question {i}/{len(questions)}[/bold]")
            result = self.evaluate_question(question, verbose=verbose)
            all_results.append(result)

        # Aggregate results
        aggregated = self._aggregate_results(all_results)

        if verbose:
            self._print_summary(aggregated)

        return {
            "individual_results": all_results,
            "aggregated": aggregated,
        }

    def _aggregate_results(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Aggregate results from multiple questions.

        Args:
            results: List of individual results

        Returns:
            Aggregated statistics
        """
        graph_scores = []
        trad_scores = []
        graph_times = []
        trad_times = []

        for result in results:
            graph_scores.append(result["graph_rag"]["evaluation"]["overall_score"])
            trad_scores.append(result["traditional_rag"]["evaluation"]["overall_score"])
            graph_times.append(result["graph_rag"]["time"])
            trad_times.append(result["traditional_rag"]["time"])

        return {
            "graph_rag": {
                "avg_score": sum(graph_scores) / len(graph_scores) if graph_scores else 0,
                "avg_time": sum(graph_times) / len(graph_times) if graph_times else 0,
                "scores": graph_scores,
            },
            "traditional_rag": {
                "avg_score": sum(trad_scores) / len(trad_scores) if trad_scores else 0,
                "avg_time": sum(trad_times) / len(trad_times) if trad_times else 0,
                "scores": trad_scores,
            },
            "num_questions": len(results),
        }

    def _print_comparison(self, result: Dict[str, Any]):
        """Print comparison for a single question.

        Args:
            result: Evaluation result
        """
        table = Table(title="RAG Comparison")

        table.add_column("Metric", style="cyan")
        table.add_column("Graph RAG", style="green")
        table.add_column("Traditional RAG", style="yellow")

        # Overall score
        table.add_row(
            "Overall Score",
            f"{result['graph_rag']['evaluation']['overall_score']:.2f}/5.0",
            f"{result['traditional_rag']['evaluation']['overall_score']:.2f}/5.0",
        )

        # Individual scores
        for metric in ["relevance", "completeness", "accuracy", "coherence"]:
            table.add_row(
                metric.capitalize(),
                f"{result['graph_rag']['evaluation'][metric]['score']}/5",
                f"{result['traditional_rag']['evaluation'][metric]['score']}/5",
            )

        # Time
        table.add_row(
            "Response Time",
            f"{result['graph_rag']['time']:.2f}s",
            f"{result['traditional_rag']['time']:.2f}s",
        )

        # Context
        table.add_row(
            "Entities Found",
            str(len(result['graph_rag'].get('entities_found', []))),
            "N/A",
        )

        table.add_row(
            "Chunks Retrieved",
            str(result['graph_rag'].get('num_chunks', 0)),
            str(result['traditional_rag'].get('num_chunks', 0)),
        )

        console.print("\n")
        console.print(table)

        # Print answers
        console.print("\n[bold green]Graph RAG Answer:[/bold green]")
        console.print(result['graph_rag']['answer'])

        console.print("\n[bold yellow]Traditional RAG Answer:[/bold yellow]")
        console.print(result['traditional_rag']['answer'])

    def _print_summary(self, aggregated: Dict[str, Any]):
        """Print summary of aggregated results.

        Args:
            aggregated: Aggregated statistics
        """
        console.print("\n")
        console.print("="*60)
        console.print("[bold cyan]Summary of Evaluation Results[/bold cyan]")
        console.print("="*60)

        table = Table()
        table.add_column("System", style="cyan")
        table.add_column("Average Score", style="green")
        table.add_column("Average Time", style="yellow")

        table.add_row(
            "Graph RAG",
            f"{aggregated['graph_rag']['avg_score']:.2f}/5.0",
            f"{aggregated['graph_rag']['avg_time']:.2f}s",
        )

        table.add_row(
            "Traditional RAG",
            f"{aggregated['traditional_rag']['avg_score']:.2f}/5.0",
            f"{aggregated['traditional_rag']['avg_time']:.2f}s",
        )

        console.print(table)

        # Winner
        if aggregated['graph_rag']['avg_score'] > aggregated['traditional_rag']['avg_score']:
            winner = "Graph RAG"
            improvement = aggregated['graph_rag']['avg_score'] - aggregated['traditional_rag']['avg_score']
        else:
            winner = "Traditional RAG"
            improvement = aggregated['traditional_rag']['avg_score'] - aggregated['graph_rag']['avg_score']

        console.print(f"\n[bold green]Winner:[/bold green] {winner} (+{improvement:.2f} points)")
        console.print(f"[bold]Total questions evaluated:[/bold] {aggregated['num_questions']}")
        console.print("="*60)
