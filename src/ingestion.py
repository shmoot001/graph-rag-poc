"""Document ingestion and knowledge graph construction."""

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from rich.console import Console
from rich.progress import track
from tqdm import tqdm

from src.config import settings
from src.graph_db import Neo4jGraphDB
from src.llm_factory import get_llm

console = Console()


class DocumentLoader:
    """Load documents from various formats."""

    @staticmethod
    def load_txt(file_path: Path) -> str:
        """Load text from .txt file."""
        return file_path.read_text(encoding="utf-8")

    @staticmethod
    def load_pdf(file_path: Path) -> str:
        """Load text from .pdf file."""
        try:
            from pypdf import PdfReader
            reader = PdfReader(file_path)
            text = ""
            for page in reader.pages:
                text += page.extract_text()
            return text
        except ImportError:
            console.print("[red]pypdf not installed. Install with: pip install pypdf[/red]")
            raise

    @staticmethod
    def load_docx(file_path: Path) -> str:
        """Load text from .docx file."""
        try:
            from docx import Document as DocxDocument
            doc = DocxDocument(file_path)
            return "\n".join([paragraph.text for paragraph in doc.paragraphs])
        except ImportError:
            console.print("[red]python-docx not installed. Install with: pip install python-docx[/red]")
            raise

    @classmethod
    def load_document(cls, file_path: Path) -> str:
        """Load document based on file extension.

        Args:
            file_path: Path to the document

        Returns:
            Document text content
        """
        suffix = file_path.suffix.lower()
        loaders = {
            ".txt": cls.load_txt,
            ".pdf": cls.load_pdf,
            ".docx": cls.load_docx,
            ".doc": cls.load_docx,
        }

        if suffix not in loaders:
            raise ValueError(f"Unsupported file format: {suffix}")

        return loaders[suffix](file_path)


class EntityExtractor:
    """Extract entities and relationships from text using LLM."""

    def __init__(self, provider: Optional[str] = None):
        """Initialize entity extractor.

        Args:
            provider: LLM provider (ollama, anthropic, openai). If None, uses config setting.
        """
        self.llm = get_llm(provider=provider, temperature=0)

        self.extraction_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert at extracting entities and relationships from text to build a knowledge graph.

Your task is to identify:
1. Entities: Important concepts, people, organizations, locations, events, etc.
2. Relationships: How entities relate to each other

Return your response as a JSON object with this structure:
{{
    "entities": [
        {{
            "name": "entity name",
            "type": "entity type (e.g., PERSON, ORGANIZATION, CONCEPT, LOCATION)",
            "description": "brief description"
        }}
    ],
    "relationships": [
        {{
            "from": "source entity name",
            "to": "target entity name",
            "type": "relationship type (e.g., WORKS_FOR, LOCATED_IN, RELATED_TO)",
            "description": "brief description of the relationship"
        }}
    ]
}}

Guidelines:
- Extract 5-15 most important entities per chunk
- Entity names should be consistent (use canonical forms)
- Relationship types should be uppercase with underscores (e.g., WORKS_FOR, PART_OF)
- Be specific with entity types
- Only extract relationships between entities you've identified
"""),
            ("user", "Extract entities and relationships from this text:\n\n{text}")
        ])

    def extract(self, text: str) -> Dict[str, List[Dict[str, Any]]]:
        """Extract entities and relationships from text.

        Args:
            text: Input text

        Returns:
            Dictionary with entities and relationships
        """
        try:
            chain = self.extraction_prompt | self.llm
            response = chain.invoke({"text": text})

            # Parse JSON from response
            content = response.content

            # Try to extract JSON from markdown code blocks if present
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()

            result = json.loads(content)

            # Validate structure
            if "entities" not in result or "relationships" not in result:
                console.print("[yellow]Warning: Invalid extraction format, returning empty result[/yellow]")
                return {"entities": [], "relationships": []}

            return result

        except json.JSONDecodeError as e:
            console.print(f"[red]Failed to parse extraction result: {e}[/red]")
            console.print(f"[yellow]Response was: {response.content[:500]}[/yellow]")
            return {"entities": [], "relationships": []}
        except Exception as e:
            console.print(f"[red]Extraction error: {e}[/red]")
            return {"entities": [], "relationships": []}


class GraphRAGIngestion:
    """Ingest documents and build knowledge graph."""

    def __init__(
        self,
        graph_db: Optional[Neo4jGraphDB] = None,
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
    ):
        """Initialize ingestion pipeline.

        Args:
            graph_db: Neo4j graph database instance
            chunk_size: Size of text chunks
            chunk_overlap: Overlap between chunks
        """
        self.graph_db = graph_db or Neo4jGraphDB()
        self.chunk_size = chunk_size or settings.chunk_size
        self.chunk_overlap = chunk_overlap or settings.chunk_overlap

        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
        )

        self.entity_extractor = EntityExtractor()

    def _generate_chunk_id(self, text: str, index: int) -> str:
        """Generate unique ID for a chunk.

        Args:
            text: Chunk text
            index: Chunk index

        Returns:
            Unique chunk ID
        """
        hash_obj = hashlib.md5(text.encode())
        return f"chunk_{index}_{hash_obj.hexdigest()[:8]}"

    def ingest_document(
        self,
        file_path: Path,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, int]:
        """Ingest a document and build knowledge graph.

        Args:
            file_path: Path to document
            metadata: Optional metadata

        Returns:
            Statistics about ingestion
        """
        console.print(f"\n[cyan]Processing document: {file_path.name}[/cyan]")

        # Load document
        text = DocumentLoader.load_document(file_path)
        console.print(f"[green]✓ Loaded document ({len(text)} characters)[/green]")

        # Split into chunks
        chunks = self.text_splitter.split_text(text)
        console.print(f"[green]✓ Split into {len(chunks)} chunks[/green]")

        stats = {
            "chunks": len(chunks),
            "entities": 0,
            "relationships": 0,
        }

        # Process each chunk
        for i, chunk in enumerate(track(chunks, description="Extracting entities...")):
            chunk_id = self._generate_chunk_id(chunk, i)

            # Add chunk to graph
            chunk_metadata = {
                "source": str(file_path),
                "chunk_index": i,
                **(metadata or {})
            }
            self.graph_db.add_document_chunk(chunk, chunk_id, chunk_metadata)

            # Extract entities and relationships
            extraction = self.entity_extractor.extract(chunk)

            # Add entities to graph
            for entity in extraction.get("entities", []):
                self.graph_db.create_entity(
                    entity_type=entity.get("type", "ENTITY"),
                    properties={
                        "name": entity["name"],
                        "description": entity.get("description", ""),
                    }
                )
                # Link entity to chunk
                self.graph_db.link_entity_to_chunk(entity["name"], chunk_id)
                stats["entities"] += 1

            # Add relationships to graph
            for rel in extraction.get("relationships", []):
                self.graph_db.create_relationship(
                    from_entity=rel["from"],
                    to_entity=rel["to"],
                    relationship_type=rel.get("type", "RELATED_TO"),
                    properties={"description": rel.get("description", "")}
                )
                stats["relationships"] += 1

        console.print(f"\n[green]✓ Ingestion complete![/green]")
        console.print(f"  • Entities: {stats['entities']}")
        console.print(f"  • Relationships: {stats['relationships']}")
        console.print(f"  • Chunks: {stats['chunks']}")

        return stats

    def ingest_directory(
        self,
        directory: Path,
        pattern: str = "**/*",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Ingest all documents in a directory.

        Args:
            directory: Directory path
            pattern: Glob pattern for files
            metadata: Optional metadata

        Returns:
            Aggregated statistics
        """
        files = list(directory.glob(pattern))
        supported_extensions = {".txt", ".pdf", ".docx", ".doc"}
        files = [f for f in files if f.suffix.lower() in supported_extensions]

        console.print(f"\n[cyan]Found {len(files)} documents to process[/cyan]")

        total_stats = {
            "files": len(files),
            "chunks": 0,
            "entities": 0,
            "relationships": 0,
        }

        for file_path in files:
            try:
                stats = self.ingest_document(file_path, metadata)
                total_stats["chunks"] += stats["chunks"]
                total_stats["entities"] += stats["entities"]
                total_stats["relationships"] += stats["relationships"]
            except Exception as e:
                console.print(f"[red]✗ Failed to process {file_path.name}: {e}[/red]")

        console.print(f"\n[green bold]Total ingestion stats:[/green bold]")
        console.print(f"  • Files: {total_stats['files']}")
        console.print(f"  • Entities: {total_stats['entities']}")
        console.print(f"  • Relationships: {total_stats['relationships']}")
        console.print(f"  • Chunks: {total_stats['chunks']}")

        return total_stats
