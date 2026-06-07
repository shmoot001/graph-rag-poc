"""Configuration management for Graph RAG POC."""

import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings

# Load environment variables
load_dotenv()


class Settings(BaseSettings):
    """Application settings."""

    # LLM Provider Selection
    llm_provider: str = Field(default="ollama", env="LLM_PROVIDER")  # ollama, anthropic, openai

    # API Keys (only needed for paid providers)
    anthropic_api_key: Optional[str] = Field(default="", env="ANTHROPIC_API_KEY")
    openai_api_key: Optional[str] = Field(default="", env="OPENAI_API_KEY")

    # Neo4j Configuration
    neo4j_uri: str = Field(default="bolt://localhost:7687", env="NEO4J_URI")
    neo4j_username: str = Field(default="neo4j", env="NEO4J_USERNAME")
    neo4j_password: str = Field(default="", env="NEO4J_PASSWORD")

    # Model Configuration
    # Ollama (FREE - local)
    ollama_base_url: str = Field(default="http://localhost:11434", env="OLLAMA_BASE_URL")
    ollama_model: str = Field(default="llama3.1", env="OLLAMA_MODEL")  # or mistral, llama2, etc.

    # Anthropic (paid)
    claude_model: str = Field(default="claude-3-5-sonnet-20241022", env="CLAUDE_MODEL")

    # OpenAI (paid)
    openai_model: str = Field(default="gpt-4o-mini", env="OPENAI_MODEL")

    # Embeddings
    embedding_model: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2",
        env="EMBEDDING_MODEL"
    )

    # Paths
    project_root: Path = Field(default_factory=lambda: Path(__file__).parent.parent)
    data_dir: Path = Field(default_factory=lambda: Path(__file__).parent.parent / "data")

    # Graph RAG Configuration
    chunk_size: int = Field(default=1000, env="CHUNK_SIZE")
    chunk_overlap: int = Field(default=200, env="CHUNK_OVERLAP")
    max_entities_per_chunk: int = Field(default=10, env="MAX_ENTITIES_PER_CHUNK")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


# Global settings instance
settings = Settings()
