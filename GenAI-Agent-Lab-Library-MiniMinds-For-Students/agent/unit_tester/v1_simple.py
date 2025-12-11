from ..base import Agent, BaseAgentState, LLMClient, ToolRegistry
from tools.toolkit.builtin import code_tools, file_tools, json_tools
from pathlib import Path
import json


class SimpleUnitTesterAgent(Agent):
    def __init__(self, llm: LLMClient,  max_iterations: int = 100):
        # Create tool registry with needed tools for testing
        tool_registry = ToolRegistry()
        tool_registry.register_from_module(code_tools)
        tool_registry.register_from_module(file_tools)
        tool_registry.register_from_module(json_tools)

        super().__init__(llm, tool_registry, max_iterations)
        
        # Initialize state with system prompt
        # Read prompts/unit_tester_v1.txt
        prompt_path = Path(__file__).parent.parent.parent / "prompts" / "unit_tester_v1.txt"
        system_prompt_template = prompt_path.read_text(encoding="utf-8")
        
        # Format system prompt with tools
        system_prompt = system_prompt_template.format(tools=self.tool_registry.to_string())
        
        # Add system message to initial_state
        self.inital_state.add_message(role="system", content=system_prompt)

    
    def start_point(self, user_query) -> BaseAgentState:
        """ Start Point of State for example start of user query or anything """
        state = self.inital_state
        state.add_message(role="user", content=user_query)

        return state
    
    def run(self, state: BaseAgentState) -> BaseAgentState:
        # 1) Call LLM
        response = self.llm_generate(state)

        # 2) Add assistant response using state.add_message
        # Only include tool_calls if they exist (Groq API doesn't accept null)
        tool_calls = response.get("tool_calls")
        if tool_calls:
            state.add_message(
                role="assistant", 
                content=response.get("content", ""),
                tool_calls=tool_calls
            )
        else:
            state.add_message(
                role="assistant", 
                content=response.get("content", "")
            )

        # 3) Set Stop condition - check if finished or content indicates completion
        content = response.get("content") or ""
        if "finished" in content.lower() and "true" in content.lower():
            state.is_finished = True
            return state

        # 4) Execute tool calls if any
        tool_calls = tool_calls or []
        for tool_call in tool_calls:
            if tool_call.get("type") != "function":
                continue
            result = self.call_tool(tool_call)
            state.add_message(
                role="tool",
                content=json.dumps(result) if not isinstance(result, str) else result,
                tool_call_id=tool_call.get("id")
            )
        
        # 5) Return the updated state
        return state
