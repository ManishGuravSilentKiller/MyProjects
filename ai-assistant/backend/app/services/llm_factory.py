import os
from typing import Any
from langchain_core.language_models.chat_models import BaseChatModel
from app.config import settings


def get_chat_model(
    provider: str | None = None,
    model: str | None = None,
    temperature: float = 0.2,
    **kwargs: Any
) -> BaseChatModel:
    """
    Universal Model Factory for LangChain Deep Agents.
    Supports:
      - 'google_genai' (e.g. gemini-3.1-flash-lite, gemini-2.5-flash)
      - 'openai' (e.g. gpt-4o, gpt-4o-mini)
      - 'anthropic' (e.g. claude-3-5-sonnet, claude-3-7-sonnet)
      - 'litellm' (e.g. ollama/llama3, together_ai/deepseek-r1, custom vLLM/proxy)
    """
    prov = (provider or settings.LLM_PROVIDER or "google_genai").lower().strip()
    mod = model or settings.LLM_MODEL or "gemini-3.1-flash-lite"

    # 1. Google Gemini via langchain-google-genai
    if prov in ("google_genai", "google", "gemini"):
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            return ChatGoogleGenerativeAI(
                model=mod,
                google_api_key=settings.GEMINI_API_KEY,
                temperature=temperature,
                **kwargs
            )
        except ImportError:
            pass

    # 2. LiteLLM proxy / Open Source models
    if prov in ("litellm", "ollama", "together", "together_ai", "vllm"):
        try:
            from langchain_community.chat_models import ChatLiteLLM
            litellm_kwargs = {}
            if settings.LITELLM_API_BASE:
                litellm_kwargs["api_base"] = settings.LITELLM_API_BASE
            return ChatLiteLLM(
                model=mod if "/" in mod or prov == "litellm" else f"{prov}/{mod}",
                temperature=temperature,
                **litellm_kwargs,
                **kwargs
            )
        except ImportError:
            pass

    # 3. OpenAI
    if prov in ("openai", "azure_openai"):
        try:
            from langchain_community.chat_models import ChatOpenAI
            return ChatOpenAI(
                model=mod,
                api_key=settings.OPENAI_API_KEY or os.getenv("OPENAI_API_KEY"),
                temperature=temperature,
                **kwargs
            )
        except ImportError:
            pass

    # 4. Anthropic
    if prov in ("anthropic", "claude"):
        try:
            from langchain_anthropic import ChatAnthropic
            return ChatAnthropic(
                model=mod,
                api_key=settings.ANTHROPIC_API_KEY or os.getenv("ANTHROPIC_API_KEY"),
                temperature=temperature,
                **kwargs
            )
        except ImportError:
            pass

    # 5. General fallback via LangChain's init_chat_model
    try:
        from langchain.chat_models import init_chat_model
        return init_chat_model(
            model=mod,
            model_provider=prov if prov != "litellm" else None,
            temperature=temperature,
            **kwargs
        )
    except Exception as e:
        # Fallback to direct Gemini if available
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            return ChatGoogleGenerativeAI(
                model="gemini-3.1-flash-lite",
                google_api_key=settings.GEMINI_API_KEY,
                temperature=temperature
            )
        except Exception:
            raise RuntimeError(f"Unable to initialize chat model for provider '{prov}' and model '{mod}': {e}")
