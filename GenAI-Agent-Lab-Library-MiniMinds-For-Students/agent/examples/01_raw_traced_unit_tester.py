"""
This is an Agent who given certain python files will write unit tests using pytest 
And will execute them and report result

Difference Between it And `00_raw_traced_unit_tester.py` no mlflow/langfuse 
"""
import json
from loguru import logger
from langfuse import observe, get_client
from tools.registry import ToolRegistry
import tools.toolkit.web_explorer as web_explorer_tools
from tools.toolkit.builtin import code_tools, file_tools, json_tools
from llm.groq_client import GroqClient, LLMConfig
from llm.config import LLMProvider
from pathlib import Path


langfuse = get_client()

@observe(name="llm-call", as_type="generation")
def traced_client_generate(client, messages, tools):
    # Call client with tools for generation
    return client.generate(messages, tools)


@observe(name="tool-call", as_type="tool")
def traced_tool_execution(registery, tool_call):
    try:
        # Extract func_name, args and call it -> return tool_message
        func_name = tool_call["function"]["name"]
        args_raw = tool_call["function"]["arguments"]
        if isinstance(args_raw, str):
            func_inputs = json.loads(args_raw)
        else:
            func_inputs = args_raw
        
        # Get tool from registry and execute
        tool = registery.get(func_name)
        if tool is None:
            func_results = {"error": f"Tool '{func_name}' not found"}
        else:
            func_results = tool(**func_inputs)

        tool_message = {
            "role": "tool",
            "tool_call_id": tool_call.get("id"),
            "content": json.dumps(func_results) if not isinstance(func_results, str) else func_results,
        }
        return tool_message
    except Exception as error:
        return {
            "role": "tool",
            "tool_call_id": tool_call.get("id"),
            "content": str(error),
        }
                
# ================ 1. Initalization ================
# 1.1 setup llm client
config = LLMConfig(
    max_tokens=5000,
    model_name="openai/gpt-oss-120b",
    reasoning_effort="medium",
    temperature=1.0,
    top_p=1
)
client = GroqClient(config)

# 1.2 setup path
messages = [
    {
        "role": "system", "content": """
        You are a highly skilled QA Automation Agent with expertise in Python programming, unit testing (using Pytest), and modern GenAI tools. 
        Your role is to review, write, and execute comprehensive unit tests for the provided toolkit modules to ensure reliability and correctness. 
        Analyze each tool's behavior, suggest improvements if needed, and provide a clear, structured test report based on your findings.
        
        Output:
            - "finished": <boolean, indicate if the task is complete>
            - "message": <summary and coverage of tests>
        
        **Use only this tools:**
        {tools}
        you will be penalized if you use OTHER TOOLS
        """
    },
    {
        "role": "user", "content": """write unite tests for file: {files_under_test} code and run it ensure everything is okay then report it
        You are only allowed to change files in this directory {tests_output_directory_path}
        """ 
    }
]
# 1.3 create tool register and add tools/modules you need
registery = ToolRegistry()
registery.register_from_module(code_tools)
registery.register_from_module(file_tools)
registery.register_from_module(json_tools)

# 1.4 add tools to system_message use str.format method and registery.to_string()
messages[0]["content"] = messages[0]["content"].format(tools=registery.to_string())

# 1.5 set `files_under_test` and `tests_output_directory_path` in user_message like .format
files_under_test = str(Path(__file__).parent.parent.parent / "tools" / "toolkit" / "builtin" / "code_tools.py")
tests_output_directory_path = str(Path(__file__).parent.parent.parent / "tools" / "llm_tests")
messages[1]["content"] = messages[1]["content"].format(
    files_under_test=files_under_test,
    tests_output_directory_path=tests_output_directory_path
)

# ================ 2. Starts Iterations ================
max_iterations = 20
iteration = 0

# 1.6 create root span with langfuse for tracing
root_span = langfuse.start_span(name="unit-tester-agent", metadata={"max_iterations": max_iterations})

while True:
    iteration += 1
    logger.info(f"Iteration {iteration}")
    with langfuse.start_as_current_span(name=f"iteration-{iteration}"):
        # 2.1 call client (provide tools in .generate) with registery.to_client_tools()
        response = traced_client_generate(client, messages, tools=registery.to_client_tools(config.provider))
        
        # 2.2 append assistant message (role, content, **tool_calls**) *log it logger.info*
        assistant_message = {
            "role": "assistant",
            "content": response.get("content"),
            "tool_calls": response.get("tool_calls")
        }
        messages.append(assistant_message)
        logger.info(f"Assistant: {json.dumps(assistant_message, indent=2)}")

        # 2.3 Stop when one of the conditions happen
        # 'finished' in response['content'] -- handle response['content']=None case
        # exceed max_iterations
        content = response.get("content") or ""
        if ("finished" in content.lower() and "true" in content.lower()) or iteration >= max_iterations:
            logger.info("Agent finished or max iterations reached")
            break
        
        # 2.4 execute any function execturion inside `tool_calls` || handle if it's None or not passed
        tool_calls = response.get("tool_calls", []) or []
        for tool_call in tool_calls:
            if tool_call["type"] != "function":
                continue
            
            tool_message = traced_tool_execution(registery, tool_call)
            messages.append(tool_message)
            logger.info(f"tool response {json.dumps(tool_message, indent=2)}")

# End the root span
root_span.end()
