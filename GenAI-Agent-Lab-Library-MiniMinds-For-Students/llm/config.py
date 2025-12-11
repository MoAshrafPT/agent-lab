import os
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class LLMProvider(str, Enum):
    """Supported LLM providers"""
    GROQ = "groq"
    GEMINI = "gemini"
    OPENAI = "openai"

class LLMConfig(BaseModel):
    """Configuration for LLM providers"""
    
    provider: LLMProvider = Field(default=LLMProvider.GROQ, description="The LLM provider to use")
    
    base_url: Optional[str] = Field( default=None, description="API Base URL (only needed for custom endpoints)")

    model_name: str = Field( default="llama-3.1-70b-versatile", description="model name")
    
    # Common configuration
    temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=2.0,
        description="Controls randomness in output generation. Higher values (e.g., 1.5) make output more creative/random, lower values (e.g., 0.2) make it more deterministic/focused."
    )
    
    top_p: float = Field(
        default=0.7,
        ge=0.0,
        le=1.0,
        description="Nucleus sampling parameter. Controls diversity by limiting token selection to the smallest set whose cumulative probability exceeds top_p. Lower values = more focused, higher = more diverse."
    )
    
    max_tokens: Optional[int] = Field(
        default=None,
        description="Maximum number of tokens to generate in the response. If None, uses the model's default limit."
    )
    
    reasoning_effort: Optional[str] = Field(
        default=None,
        description="Controls how much reasoning/thinking effort the model uses before responding. Available values depend on the model (e.g., 'low', 'medium', 'high' for some models). Higher effort may produce more thoughtful responses but takes longer and costs more. Primarily used with reasoning-capable models like o1, o1-mini, etc."
    )