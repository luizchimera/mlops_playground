"""OpenAI LLM client for text generation."""

from typing import Dict, List, Optional

import openai
import structlog
import tiktoken
from tenacity import retry, stop_after_attempt, wait_exponential

logger = structlog.get_logger(__name__)


class OpenAIClient:
    """OpenAI GPT client with rate limiting and cost tracking."""

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-3.5-turbo",
        temperature: float = 0.7,
        max_tokens: int = 500,
        top_p: float = 1.0,
        max_retries: int = 3,
        timeout: int = 30
    ):
        """
        Initialize OpenAI client.
        
        Args:
            api_key: OpenAI API key.
            model: Model to use.
            temperature: Sampling temperature.
            max_tokens: Maximum tokens in response.
            top_p: Nucleus sampling parameter.
            max_retries: Retry attempts on failure.
            timeout: Request timeout in seconds.
        """
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.top_p = top_p
        self.max_retries = max_retries
        self.timeout = timeout
        
        # Initialize OpenAI
        openai.api_key = api_key
        
        # Usage tracking
        self.total_prompt_tokens = 0
        self.total_completion_tokens = 0
        self.total_requests = 0
        
        # Tokenizer for counting
        try:
            self.tokenizer = tiktoken.encoding_for_model(model)
        except Exception:
            self.tokenizer = tiktoken.get_encoding("cl100k_base")
        
        self.logger = logger.bind(component="OpenAIClient")

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    def generate(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> Dict[str, any]:
        """
        Generate completion from messages.
        
        Args:
            messages: List of message dictionaries.
            temperature: Override default temperature.
            max_tokens: Override default max_tokens.
            
        Returns:
            Dictionary with response and metadata.
        """
        try:
            response = openai.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature or self.temperature,
                max_tokens=max_tokens or self.max_tokens,
                top_p=self.top_p,
                timeout=self.timeout
            )
            
            # Extract response
            content = response.choices[0].message.content
            finish_reason = response.choices[0].finish_reason
            
            # Update tracking
            self.total_prompt_tokens += response.usage.prompt_tokens
            self.total_completion_tokens += response.usage.completion_tokens
            self.total_requests += 1
            
            self.logger.info(
                "generated_completion",
                model=self.model,
                prompt_tokens=response.usage.prompt_tokens,
                completion_tokens=response.usage.completion_tokens,
                finish_reason=finish_reason
            )
            
            return {
                "content": content,
                "finish_reason": finish_reason,
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens
            }
            
        except Exception as e:
            self.logger.error(
                "generation_error",
                error=str(e),
                model=self.model
            )
            raise

    def generate_from_prompt(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: Optional[float] = None
    ) -> Dict[str, any]:
        """
        Generate from system and user prompts.
        
        Args:
            system_prompt: System prompt.
            user_prompt: User prompt.
            temperature: Optional temperature override.
            
        Returns:
            Response dictionary.
        """
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        return self.generate(messages, temperature=temperature)

    def count_tokens(self, text: str) -> int:
        """
        Count tokens in text.
        
        Args:
            text: Text to count.
            
        Returns:
            Number of tokens.
        """
        try:
            return len(self.tokenizer.encode(text))
        except Exception:
            return len(text) // 4

    def count_message_tokens(self, messages: List[Dict[str, str]]) -> int:
        """
        Count tokens in messages.
        
        Args:
            messages: List of messages.
            
        Returns:
            Total token count.
        """
        # Rough estimate - each message has overhead
        total = 3  # Every reply is primed with assistant
        
        for message in messages:
            total += 4  # Message overhead
            total += self.count_tokens(message.get("content", ""))
        
        return total

    def get_usage_stats(self) -> Dict[str, any]:
        """
        Get API usage statistics.
        
        Returns:
            Usage statistics dictionary.
        """
        total_tokens = self.total_prompt_tokens + self.total_completion_tokens
        
        # GPT-3.5-turbo pricing (approximate)
        cost_per_1k_prompt = 0.0015
        cost_per_1k_completion = 0.002
        
        estimated_cost = (
            (self.total_prompt_tokens / 1000 * cost_per_1k_prompt) +
            (self.total_completion_tokens / 1000 * cost_per_1k_completion)
        )
        
        return {
            "total_requests": self.total_requests,
            "total_prompt_tokens": self.total_prompt_tokens,
            "total_completion_tokens": self.total_completion_tokens,
            "total_tokens": total_tokens,
            "estimated_cost_usd": round(estimated_cost, 4)
        }

