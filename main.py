#!/usr/bin/env python3
"""Main CLI for Graph RAG POC."""

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

from src.evaluation import RAGEvaluator
from src.graph_db import Neo4jGraphDB
from src.ingestion import GraphRAGIngestion
from src.llm_factory import print_provider_status
from src.query import GraphRAGQuery
from src.visualization import GraphVisualizer

app = typer.Typer(help="Graph RAG POC - Knowledge Graph-based Retrieval Augmented Generation")
console = Console()


@app.command()
def ingest(
    path: Path = typer.Argument(..., help="Path to document or directory"),
    clear: bool = typer.Option(False, "--clear", help="Clear database before ingestion"),
):
    """Ingest documents into the knowledge graph."""
    try:
        with Neo4jGraphDB() as graph_db:
            if clear:
                console.print("[yellow]Clearing database...[/yellow]")
                graph_db.clear_database()

            ingestion = GraphRAGIngestion(graph_db=graph_db)

            if path.is_file():
                ingestion.ingest_document(path)
            elif path.is_dir():
                ingestion.ingest_directory(path)
            else:
                console.print(f"[red]Path not found: {path}[/red]")
                raise typer.Exit(1)

            # Print stats
            stats = graph_db.get_graph_stats()
            console.print("\n[green]Knowledge graph updated![/green]")
            console.print(f"Total nodes: {stats['total_nodes']}")
            console.print(f"Total relationships: {stats['total_relationships']}")

    except Exception as e:
        console.print(f"[red]Error during ingestion: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def query(
    question: str = typer.Argument(..., help="Question to ask"),
    max_hops: int = typer.Option(2, "--hops", help="Maximum graph traversal hops"),
    max_chunks: int = typer.Option(5, "--chunks", help="Maximum document chunks"),
):
    """Query the Graph RAG system."""
    try:
        with Neo4jGraphDB() as graph_db:
            rag = GraphRAGQuery(graph_db=graph_db)
            rag.query(question, max_hops=max_hops, max_chunks=max_chunks, verbose=True)

    except Exception as e:
        console.print(f"[red]Error during query: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def visualize(
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output HTML file path"),
    entity: Optional[str] = typer.Option(None, "--entity", "-e", help="Visualize subgraph for entity"),
    limit: int = typer.Option(100, "--limit", "-l", help="Maximum nodes to visualize"),
):
    """Visualize the knowledge graph."""
    try:
        with Neo4jGraphDB() as graph_db:
            visualizer = GraphVisualizer(graph_db=graph_db)

            if entity:
                output_path = visualizer.visualize_entity_subgraph(
                    entity_name=entity,
                    output_path=output,
                )
            else:
                output_path = visualizer.visualize_interactive(
                    output_path=output,
                    limit=limit,
                )

            console.print(f"\n[green]Open the visualization in your browser:[/green]")
            console.print(f"file://{output_path.absolute()}")

    except Exception as e:
        console.print(f"[red]Error during visualization: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def stats():
    """Display knowledge graph statistics."""
    try:
        with Neo4jGraphDB() as graph_db:
            visualizer = GraphVisualizer(graph_db=graph_db)
            report = visualizer.get_statistics_report()
            console.print(report)

    except Exception as e:
        console.print(f"[red]Error getting stats: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def evaluate(
    questions: list[str] = typer.Argument(..., help="Questions to evaluate"),
):
    """Evaluate Graph RAG vs Traditional RAG."""
    try:
        with Neo4jGraphDB() as graph_db:
            evaluator = RAGEvaluator(graph_db=graph_db)

            if len(questions) == 1:
                evaluator.evaluate_question(questions[0], verbose=True)
            else:
                evaluator.evaluate_questions(questions, verbose=True)

    except Exception as e:
        console.print(f"[red]Error during evaluation: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def clear():
    """Clear the knowledge graph database."""
    confirm = typer.confirm("Are you sure you want to clear the entire database?")
    if confirm:
        try:
            with Neo4jGraphDB() as graph_db:
                graph_db.clear_database()
                console.print("[green]Database cleared successfully![/green]")
        except Exception as e:
            console.print(f"[red]Error clearing database: {e}[/red]")
            raise typer.Exit(1)
    else:
        console.print("[yellow]Operation cancelled[/yellow]")


@app.command()
def providers():
    """Show status of available LLM providers."""
    try:
        print_provider_status()
    except Exception as e:
        console.print(f"[red]Error checking providers: {e}[/red]")
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
