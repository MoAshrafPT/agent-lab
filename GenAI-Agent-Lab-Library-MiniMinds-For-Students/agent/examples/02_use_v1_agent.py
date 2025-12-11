from agent.unit_tester.v1_simple import SimpleUnitTesterAgent
from llm.groq_client import GroqClient
from llm.config import LLMConfig, LLMProvider
from pathlib import Path

# 1. llm client
# Note: llama3-70b-8192 or llama-3.1-70b-versatile have better tool calling support
config = LLMConfig(
    provider=LLMProvider.GROQ,
    max_tokens=4000,
    model_name="openai/gpt-oss-120b",  # Better tool calling support than llama-3.3
    temperature=0.7,
    top_p=0.9
)
client = GroqClient(config)

# 2. user query
tests_output_directory_path = Path("tools/llm_tests")
tests_output_directory_path.mkdir(exist_ok=True, parents=True)

files_under_test = ["tools/toolkit/web_explorer.py",]
user_query = f"""write unite tests for file: {files_under_test} code and run it ensure everything is okay then report it
        You are only allowed to change files in this directory {str(tests_output_directory_path)}
        """
        
# 3. run agent (max_iterations=10 to prevent runaway token usage)

agent = SimpleUnitTesterAgent(client, max_iterations=10)

state = agent.iterate(user_query = user_query)

print(state)