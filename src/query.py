"""Graph RAG query system."""

from typing import Any, Dict, List, Optional

from langchain_core.prompts import ChatPromptTemplate
from rich.console import Console
from sentence_transformers import SentenceTransformer

from src.config import settings
from src.graph_db import Neo4jGraphDB
from src.llm_factory import get_llm

console = Console()


class GraphRAGQuery:
    """Query system using knowledge graph for retrieval."""

    def __init__(
        self,
        graph_db: Optional[Neo4jGraphDB] = None,
        provider: Optional[str] = None,
    ):
        """Initialize Graph RAG query system.

        Args:
            graph_db: Neo4j graph database instance
            provider: LLM provider (ollama, anthropic, openai). If None, uses config setting.
        """
        self.graph_db = graph_db or Neo4jGraphDB()
        self.llm = get_llm(provider=provider, temperature=0)

        # Entity extraction for query
        self.entity_extraction_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert at identifying key entities in questions.

Extract the most important entities (people, organizations, concepts, locations, etc.) from the user's question.
Return ONLY a JSON array of entity names, nothing else.

Example:
Question: "What is the relationship between Apple and Steve Jobs?"
Response: ["Apple", "Steve Jobs"]

Question: "How does photosynthesis work in plants?"
Response: ["photosynthesis", "plants"]
"""),
            ("user", "{question}")
        ])

        # Answer generation prompt
        self.answer_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a helpful AI assistant that answers questions using information from a knowledge graph.

You will be provided with:
1. The user's question
2. Relevant context retrieved from the knowledge graph (entities, relationships, and document chunks)

Your task is to:
- Answer the question accurately based on the provided context
- Cite specific entities and relationships when relevant
- If the context doesn't contain enough information, say so clearly
- Be concise but comprehensive

Format your answer in a clear, structured way."""),
            ("user", """Question: {question}

Context from Knowledge Graph:
{context}

Please provide a comprehensive answer based on the context above.""")
        ])

    def _extract_query_entities(self, question: str) -> List[str]:
        """Extract key entities from the user's question.

        Args:
            question: User question

        Returns:
            List of entity names
        """
        try:
            chain = self.entity_extraction_prompt | self.llm
            response = chain.invoke({"question": question})

            content = response.content.strip()

            # Try to extract JSON from markdown code blocks if present
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()

            import json
            entities = json.loads(content)

            if isinstance(entities, list):
                return entities
            else:
                console.print("[yellow]Warning: Entity extraction didn't return a list[/yellow]")
                return []

        except Exception as e:
            console.print(f"[yellow]Entity extraction failed: {e}[/yellow]")
            # Fallback: search for capitalized words
            words = question.split()
            return [w for w in words if w[0].isupper() and len(w) > 2][:5]

    def _retrieve_graph_context(
        self,
        entities: List[str],
        max_hops: int = 2,
        max_chunks: int = 5,
    ) -> Dict[str, Any]:
        """Retrieve relevant context from the knowledge graph.

        Args:
            entities: List of entity names
            max_hops: Maximum graph traversal hops
            max_chunks: Maximum document chunks to retrieve

        Returns:
            Dictionary with retrieved context
        """
        context = {
            "entities": {},
            "relationships": [],
            "chunks": []
        }

        # Search for entities
        all_found_entities = []
        for entity in entities:
            found = self.graph_db.search_entities(entity, limit=3)
            all_found_entities.extend(found)

        # Get context for each found entity
        seen_chunks = set()
        for entity_data in all_found_entities[:5]:  # Limit to top 5 entities
            entity_name = entity_data["properties"].get("name")
            if not entity_name:
                continue

            # Get entity context
            entity_context = self.graph_db.get_entity_context(entity_name)

            if entity_context:
                context["entities"][entity_name] = {
                    "properties": entity_context.get("entity", {}),
                    "relationships": entity_context.get("relationships", [])
                }

                # Add unique chunks
                for chunk in entity_context.get("chunks", []):
                    if chunk and chunk not in seen_chunks:
                        seen_chunks.add(chunk)
                        context["chunks"].append(chunk)
                        if len(context["chunks"]) >= max_chunks:
                            break

        return context

    def _format_context(self, context: Dict[str, Any]) -> str:
        """Format retrieved context for LLM.

        Args:
            context: Retrieved context dictionary

        Returns:
            Formatted context string
        """
        formatted_parts = []

        # Format entities and relationships
        if context["entities"]:
            formatted_parts.append("## Entities and Relationships\n")
            for entity_name, entity_data in context["entities"].items():
                props = entity_data["properties"]
                description = props.get("description", "")

                formatted_parts.append(f"### {entity_name}")
                if description:
                    formatted_parts.append(f"Description: {description}")

                # Add relationships
                relationships = entity_data.get("relationships", [])
                if relationships:
                    formatted_parts.append("Relationships:")
                    for rel in relationships:
                        if rel.get("target"):
                            rel_desc = rel.get("properties", {}).get("description", "")
                            rel_type = rel.get("type", "RELATED_TO")
                            formatted_parts.append(f"  - {rel_type} → {rel['target']}" +
                                                   (f": {rel_desc}" if rel_desc else ""))

                formatted_parts.append("")

        # Format document chunks
        if context["chunks"]:
            formatted_parts.append("## Relevant Document Excerpts\n")
            for i, chunk in enumerate(context["chunks"], 1):
                formatted_parts.append(f"[{i}] {chunk[:500]}...")
                formatted_parts.append("")

        return "\n".join(formatted_parts)

    def query(
        self,
        question: str,
        max_hops: int = 2,
        max_chunks: int = 5,
        verbose: bool = True,
    ) -> Dict[str, Any]:
        """Query the Graph RAG system.

        Args:
            question: User question
            max_hops: Maximum graph traversal hops
            max_chunks: Maximum document chunks to retrieve
            verbose: Print detailed information

        Returns:
            Dictionary with answer and metadata
        """
        if verbose:
            console.print(f"\n[cyan]Question: {question}[/cyan]")

        # Extract entities from question
        entities = self._extract_query_entities(question)
        if verbose:
            console.print(f"[yellow]Extracted entities: {', '.join(entities)}[/yellow]")

        # Retrieve context from graph
        context = self._retrieve_graph_context(entities, max_hops, max_chunks)
        if verbose:
            console.print(f"[yellow]Retrieved: {len(context['entities'])} entities, "
                         f"{len(context['chunks'])} chunks[/yellow]")

        # Format context
        formatted_context = self._format_context(context)

        # Generate answer
        chain = self.answer_prompt | self.llm
        response = chain.invoke({
            "question": question,
            "context": formatted_context
        })

        answer = response.content

        if verbose:
            console.print(f"\n[green bold]Answer:[/green bold]")
            console.print(answer)

        return {
            "question": question,
            "answer": answer,
            "entities_found": list(context["entities"].keys()),
            "num_chunks": len(context["chunks"]),
            "context": context,
        }


class TraditionalRAG:
    """Traditional RAG system for comparison (without graph)."""

    def __init__(
        self,
        graph_db: Optional[Neo4jGraphDB] = None,
        provider: Optional[str] = None,
    ):
        """Initialize traditional RAG system.

        Args:
            graph_db: Neo4j graph database (to retrieve chunks)
            provider: LLM provider (ollama, anthropic, openai). If None, uses config setting.
        """
        self.graph_db = graph_db or Neo4jGraphDB()
        self.llm = get_llm(provider=provider, temperature=0)

        # Load embedding model for semantic search
        self.embedder = SentenceTransformer(settings.embedding_model)

        # Answer generation prompt
        self.answer_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a helpful AI assistant that answers questions using provided context.

Answer the question based only on the context provided. If the context doesn't contain enough information, say so clearly."""),
            ("user", """Question: {question}

Context:
{context}

Please provide an answer based on the context above.""")
        ])

    def _retrieve_chunks(self, question: str, top_k: int = 5) -> List[str]:
        """Retrieve relevant chunks using semantic similarity.

        Args:
            question: User question
            top_k: Number of chunks to retrieve

        Returns:
            List of relevant chunks
        """
        # Get all chunks from database
        with self.graph_db.driver.session() as session:
            result = session.run("MATCH (d:DocumentChunk) RETURN d.text as text")
            all_chunks = [record["text"] for record in result if record["text"]]

        if not all_chunks:
            return []

        # Compute embeddings
        question_embedding = self.embedder.encode([question])[0]
        chunk_embeddings = self.embedder.encode(all_chunks)

        # Compute similarities
        import numpy as np
        similarities = np.dot(chunk_embeddings, question_embedding)

        # Get top-k
        top_indices = np.argsort(similarities)[-top_k:][::-1]
        return [all_chunks[i] for i in top_indices]

    def query(self, question: str, top_k: int = 5, verbose: bool = True) -> Dict[str, Any]:
        """Query using traditional RAG.

        Args:
            question: User question
            top_k: Number of chunks to retrieve
            verbose: Print detailed information

        Returns:
            Dictionary with answer and metadata
        """
        if verbose:
            console.print(f"\n[cyan]Question: {question}[/cyan]")

        # Retrieve chunks
        chunks = self._retrieve_chunks(question, top_k)
        if verbose:
            console.print(f"[yellow]Retrieved: {len(chunks)} chunks[/yellow]")

        # Format context
        context = "\n\n".join([f"[{i+1}] {chunk[:500]}..." for i, chunk in enumerate(chunks)])

        # Generate answer
        chain = self.answer_prompt | self.llm
        response = chain.invoke({
            "question": question,
            "context": context
        })

        answer = response.content

        if verbose:
            console.print(f"\n[green bold]Answer:[/green bold]")
            console.print(answer)

        return {
            "question": question,
            "answer": answer,
            "num_chunks": len(chunks),
        }
