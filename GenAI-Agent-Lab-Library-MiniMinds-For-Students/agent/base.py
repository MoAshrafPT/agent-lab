from abc import ABC, abstractmethod
from typing import Any, Optional
from pydantic import BaseModel, Field
from langfuse import observe
from loguru import logger
import json

from llm.base import LLMClient
from tools.registry import ToolRegistry


class BaseAgentState(BaseModel):
    """
    Holds the evolving state of an agent's execution.
    """
    messages: list[dict] = Field(default_factory=list)
    is_finished: bool = False
    iteration: int = 0

    def add_message(self, role: str, content: str, **extra):
        msg = {"role": role, "content": content}
        # extra for example tool_id
        msg.update(extra)
        self.messages.append(msg)
        

class Agent(ABC):
    def __init__( self, llm: LLMClient, tool_registry: ToolRegistry, max_iterations: int = 100):
        self.llm = llm
        self.tool_registry = tool_registry
        self.max_iterations = max_iterations
        # initial state to start with
        self.inital_state = BaseAgentState()

    @abstractmethod
    def start_point(self, *args, **kwargs) -> BaseAgentState:
        """ Start Point of State for example start of user query or anything """
        raise NotImplementedError()
    
    @abstractmethod
    def run(self, state: BaseAgentState) -> BaseAgentState:
        """ Run 1 Step/Iteration """
        raise NotImplementedError()

    def iterate(self, *args, **kwargs) -> BaseAgentState:
        state = self.start_point(*args, **kwargs)
        # Iteration loop: run until finished or max iterations reached
        while not state.is_finished and state.iteration < self.max_iterations:
            state = self.run(state)
            state.iteration += 1

        return state

    # LLM WRAPPER
    @observe(name="llm-call", as_type="generation")
    def llm_generate(self, state: BaseAgentState):
        # Convert tools to client format and generate response from LLM
        tools = self.tool_registry.to_client_tools(self.llm.config.provider)
        response = self.llm.generate(state.messages, tools=tools)
        return response
    # TOOL EXECUTION WRAPPER
    @observe(name="tool-call", as_type="tool")
    def call_tool(self, tool_call):
        # Execute tool with error handling and tracing
        try:
            func_name = tool_call["function"]["name"]
            args_raw = tool_call["function"]["arguments"]
            
            # Parse arguments if they're a string
            if isinstance(args_raw, str):
                func_inputs = json.loads(args_raw)
            else:
                func_inputs = args_raw
            
            # Get tool from registry and execute
            tool = self.tool_registry.get(func_name)
            if tool is None:
                return {"error": f"Tool '{func_name}' not found in registry"}
            
            logger.debug(f"Executing tool: {func_name} with args: {func_inputs}")
            result = tool(**func_inputs)
            return result
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse tool arguments: {e}")
            return {"error": f"Invalid JSON arguments: {str(e)}"}
        except Exception as e:
            logger.error(f"Tool execution failed: {e}")
            return {"error": str(e)}