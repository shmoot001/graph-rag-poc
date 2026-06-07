"""LLM Factory - Create LLM instances based on provider configuration."""

from typing import Optional

from langchain_core.language_models import BaseChatModel
from rich.console import Console

from src.config import settings

console = Console()


def get_llm(
    provider: Optional[str] = None,
    temperature: float = 0,
) -> BaseChatModel:
    """Get LLM instance based on configured provider.

    Args:
        provider: LLM provider (ollama, anthropic, openai). If None, uses settings.llm_provider
        temperature: Temperature for generation (0 = deterministic, 1 = creative)

    Returns:
        LangChain chat model instance

    Raises:
        ValueError: If provider is not supported or required credentials are missing
    """
    provider = provider or settings.llm_provider
    provider = provider.lower()

    console.print(f"[cyan]Using LLM provider: {provider}[/cyan]")

    if provider == "ollama":
        return _get_ollama_llm(temperature)
    elif provider == "anthropic":
        return _get_anthropic_llm(temperature)
    elif provider == "openai":
        return _get_openai_llm(temperature)
    else:
        raise ValueError(
            f"Unsupported LLM provider: {provider}. "
            f"Supported providers: ollama, anthropic, openai"
        )


def _get_ollama_llm(temperature: float) -> BaseChatModel:
    """Get Ollama LLM instance (FREE - runs locally)."""
    try:
        from langchain_ollama import ChatOllama

        console.print(f"[green]✓ Using Ollama model: {settings.ollama_model}[/green]")
        console.print(f"[yellow]Make sure Ollama is running at {settings.ollama_base_url}[/yellow]")

        return ChatOllama(
            model=settings.ollama_model,
            base_url=settings.ollama_base_url,
            temperature=temperature,
        )
    except ImportError:
        console.print("[red]langchain-ollama not installed. Install with: pip install langchain-ollama[/red]")
        raise
    except Exception as e:
        console.print(f"[red]Failed to initialize Ollama: {e}[/red]")
        console.print("[yellow]Make sure Ollama is installed and running.[/yellow]")
        console.print("[yellow]Install: https://ollama.ai[/yellow]")
        console.print(f"[yellow]Then run: ollama pull {settings.ollama_model}[/yellow]")
        raise


def _get_anthropic_llm(temperature: float) -> BaseChatModel:
    """Get Anthropic Claude LLM instance (paid)."""
    try:
        from langchain_anthropic import ChatAnthropic

        if not settings.anthropic_api_key:
            raise ValueError(
                "ANTHROPIC_API_KEY not set. "
                "Get your API key from https://console.anthropic.com and add to .env"
            )

        console.print(f"[green]✓ Using Claude model: {settings.claude_model}[/green]")

        return ChatAnthropic(
            model=settings.claude_model,
            anthropic_api_key=settings.anthropic_api_key,
            temperature=temperature,
        )
    except ImportError:
        console.print("[red]langchain-anthropic not installed. Install with: pip install langchain-anthropic[/red]")
        raise


def _get_openai_llm(temperature: float) -> BaseChatModel:
    """Get OpenAI LLM instance (paid)."""
    try:
        from langchain_openai import ChatOpenAI

        if not settings.openai_api_key:
            raise ValueError(
                "OPENAI_API_KEY not set. "
                "Get your API key from https://platform.openai.com and add to .env"
            )

        console.print(f"[green]✓ Using OpenAI model: {settings.openai_model}[/green]")

        return ChatOpenAI(
            model=settings.openai_model,
            openai_api_key=settings.openai_api_key,
            temperature=temperature,
        )
    except ImportError:
        console.print("[red]langchain-openai not installed. Install with: pip install langchain-openai[/red]")
        raise


def list_available_providers() -> dict:
    """List which providers are available based on current configuration.

    Returns:
        Dictionary with provider availability status
    """
    providers = {
        "ollama": {
            "available": True,  # Ollama doesn't need API key, just needs to be running
            "free": True,
            "requires": "Ollama installed and running",
        },
        "anthropic": {
            "available": bool(settings.anthropic_api_key),
            "free": False,
            "requires": "ANTHROPIC_API_KEY in .env",
        },
        "openai": {
            "available": bool(settings.openai_api_key),
            "free": False,
            "requires": "OPENAI_API_KEY in .env",
        },
    }

    return providers


def print_provider_status():
    """Print status of available LLM providers."""
    console.print("\n[bold cyan]LLM Provider Status:[/bold cyan]")

    providers = list_available_providers()

    for name, info in providers.items():
        status = "[green]✓ Available[/green]" if info["available"] else "[red]✗ Not configured[/red]"
        free_tag = "[green](FREE)[/green]" if info["free"] else "[yellow](Paid)[/yellow]"

        console.print(f"\n{name.upper()} {free_tag}")
        console.print(f"  Status: {status}")
        console.print(f"  Requires: {info['requires']}")

    console.print(f"\n[bold]Current provider:[/bold] {settings.llm_provider}")
    console.print(f"[yellow]Change provider in .env: LLM_PROVIDER=ollama|anthropic|openai[/yellow]\n")
