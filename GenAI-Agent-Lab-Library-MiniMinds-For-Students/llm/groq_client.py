import os
from typing import Iterator
from dotenv import load_dotenv
from groq import Groq
from .base import LLMClient
from .config import LLMConfig

# Load environment variables from .env file
load_dotenv()

class GroqClient(LLMClient):
    def __init__(self, config: LLMConfig):
        super().__init__(config)
        # TODO 2: create groq client and set api_key from .env
        self.client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
    
    def generate(self, messages: [dict[str, str]], tools = None) -> dict:
        """ Main Returned Dict Fields
            - content: The text response from the model (can be None if tool_calls present)
            - role: The role of the message (always 'assistant')
            - tool_calls: List of tool calls requested by the model (optional)
            
            Note: max_tokens limits the total tokens generated.
            max_completion_tokens (used by some models) specifically limits completion tokens,
            excluding reasoning tokens in models that support extended thinking.
        """
        # Build the API call parameters
        params = {
            "model": self.config.model_name,
            "messages": messages,
            "temperature": self.config.temperature,
            "top_p": self.config.top_p,
        }
        
        # Add optional parameters
        if self.config.max_tokens is not None:
            params["max_tokens"] = self.config.max_tokens
        if tools is not None:
            params["tools"] = tools
            
        response = self.client.chat.completions.create(**params)
        return response.choices[0].message.model_dump()
    
    def stream(self, messages: [dict[str, str]], tools = None) -> Iterator[dict]:
        """Stream response tokens from the model.
        
        Streaming is useful for:
        - Providing real-time feedback to users as the response is generated
        - Reducing perceived latency for long responses
        - Allowing early termination if the response is going in the wrong direction
        """
        # Build the API call parameters
        params = {
            "model": self.config.model_name,
            "messages": messages,
            "temperature": self.config.temperature,
            "top_p": self.config.top_p,
            "stream": True,
        }
        
        # Add optional parameters
        if self.config.max_tokens is not None:
            params["max_tokens"] = self.config.max_tokens
        if tools is not None:
            params["tools"] = tools
            
        stream = self.client.chat.completions.create(**params)
        for chunk in stream:
            if chunk.choices and chunk.choices[0].delta:
                yield chunk.choices[0].delta.model_dump()
                
                
if __name__ == "__main__":
    # Initialize configuration with Groq's reasoning model (deepseek-r1-distill-llama-70b)
    # Groq offers several reasoning models including deepseek variants
    config = LLMConfig(
        model_name="deepseek-r1-distill-llama-70b",
        temperature=0.7,
        top_p=0.9,
        max_tokens=4000
    )
    client = GroqClient(config)
    
    # System prompt for QA engineer with Python, Playwright expertise
    messages = [
        {
            "role": "system", 
            "content": """You are a highly skilled QA Automation Engineer with deep expertise in:
- Python programming and best practices
- Pytest for unit testing and integration testing
- Playwright for browser automation and E2E testing
- Test-driven development (TDD) and behavior-driven development (BDD)
- CI/CD pipelines and test automation strategies
- Code review and quality assurance methodologies

You provide clear, actionable advice and well-structured code examples.""",
        },
        {
            "role": "user", 
            "content": "write a plan to build a software autonomous like cursor but for testing"   
        }
    ]
    
    # Test client.generate
    print("=== Testing generate() ===")
    response = client.generate(messages)
    print(f"Response: {response.get('content', '')[:500]}...")
    
    # Test client.stream
    # Streaming is useful because:
    # 1. User sees response in real-time, reducing perceived latency
    # 2. Can cancel early if response is going wrong direction
    # 3. Better UX for long responses
    print("\n=== Testing stream() ===")
    for chunk in client.stream(messages):
        if chunk.get('content'):
            print(chunk['content'], end='', flush=True)
    print()
    
    # Multi-turn conversation
    print("\n=== Multi-turn conversation ===")
    messages = [
        messages[0],  # Keep same system message
        {"role": "user", "content": "your name is CHATTAH tester"},        
    ]
    
    # First turn -> get answer -> print answer -> append answer to messages
    answer = client.generate(messages)
    print(f"Assistant (turn 1): {answer.get('content', '')}")
    messages.append({"role": "assistant", "content": answer.get('content', '')})
    
    # Second turn
    messages.append({"role": "user", "content": "tell me what's your name and what are languages you are expert in?"})
    answer = client.generate(messages)
    print(f"Assistant (turn 2): {answer.get('content', '')}")
    messages.append({"role": "assistant", "content": answer.get('content', '')})