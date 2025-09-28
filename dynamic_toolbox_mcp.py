#!/usr/bin/env python3
"""
Dynamic Toolbox MCP Server
An MCP server that allows AI to dynamically add and manage Python script function call tools.
"""

import asyncio
import json
import logging
import sys
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, asdict
import importlib.util
import tempfile
import os

from fastmcp import FastMCP

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DATA_DIR = Path("./toolbox_data")
TOOLS_DIR = DATA_DIR / "tools"
DATA_DIR.mkdir(exist_ok=True)
TOOLS_DIR.mkdir(exist_ok=True)

@dataclass
class ToolDefinition:
    name: str
    description: str
    code: str
    parameters: Dict[str, Any]
    created_at: str
    last_modified: str

class DynamicToolbox:
    def __init__(self):
        self.tools_file = DATA_DIR / "tools.json"
        self.registered_tools = {}
        self.load_existing_tools()

    def save_tools(self):
        """Save tools to persistent storage"""
        tools_data = {name: asdict(tool) for name, tool in self.registered_tools.items()}
        with open(self.tools_file, "w") as f:
            json.dump(tools_data, f, indent=2)

    def load_existing_tools(self):
        """Load existing tools from storage"""
        if self.tools_file.exists():
            with open(self.tools_file, "r") as f:
                tools_data = json.load(f)
                for name, data in tools_data.items():
                    self.registered_tools[name] = ToolDefinition(**data)

    def create_tool(self, name: str, description: str, code: str, parameters: Dict[str, Any]) -> str:
        """Create a new tool"""
        if name in self.registered_tools:
            return f"Tool '{name}' already exists. Use update_tool to modify it."

        # Validate the Python code
        validation_result = self._validate_code(code, name)
        if validation_result != "valid":
            return f"Code validation failed: {validation_result}"

        tool = ToolDefinition(
            name=name,
            description=description,
            code=code,
            parameters=parameters,
            created_at=datetime.now().isoformat(),
            last_modified=datetime.now().isoformat()
        )

        self.registered_tools[name] = tool
        self.save_tools()
        return f"Tool '{name}' created successfully"

    def update_tool(self, name: str, description: Optional[str] = None,
                   code: Optional[str] = None, parameters: Optional[Dict[str, Any]] = None) -> str:
        """Update an existing tool"""
        if name not in self.registered_tools:
            return f"Tool '{name}' not found"

        tool = self.registered_tools[name]

        if code:
            validation_result = self._validate_code(code, name)
            if validation_result != "valid":
                return f"Code validation failed: {validation_result}"
            tool.code = code

        if description:
            tool.description = description
        if parameters:
            tool.parameters = parameters

        tool.last_modified = datetime.now().isoformat()
        self.save_tools()
        return f"Tool '{name}' updated successfully"

    def delete_tool(self, name: str) -> str:
        """Delete a tool"""
        if name not in self.registered_tools:
            return f"Tool '{name}' not found"

        del self.registered_tools[name]
        self.save_tools()
        return f"Tool '{name}' deleted successfully"

    def list_tools(self) -> List[Dict[str, Any]]:
        """List all tools"""
        return [
            {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.parameters,
                "created_at": tool.created_at,
                "last_modified": tool.last_modified
            }
            for tool in self.registered_tools.values()
        ]

    def get_tool(self, name: str) -> Optional[Dict[str, Any]]:
        """Get a specific tool"""
        if name not in self.registered_tools:
            return None
        tool = self.registered_tools[name]
        return {
            "name": tool.name,
            "description": tool.description,
            "code": tool.code,
            "parameters": tool.parameters,
            "created_at": tool.created_at,
            "last_modified": tool.last_modified
        }

    def execute_tool(self, name: str, **kwargs) -> str:
        """Execute a tool with given parameters"""
        if name not in self.registered_tools:
            return f"Tool '{name}' not found"

        tool = self.registered_tools[name]

        try:
            # Create a temporary file with the tool code
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as temp_file:
                # Prepare the code with a main function call
                full_code = f"""
{tool.code}

if __name__ == "__main__":
    import json
    import sys

    # Get parameters from command line
    if len(sys.argv) > 1:
        params = json.loads(sys.argv[1])
    else:
        params = {{}}

    # Call the main function (assuming it exists)
    try:
        if 'main' in globals():
            result = main(**params)
        else:
            # Try to find the first function defined
            import inspect
            functions = [name for name, obj in globals().items()
                        if inspect.isfunction(obj) and not name.startswith('_')]
            if functions:
                result = globals()[functions[0]](**params)
            else:
                result = "No callable function found in tool code"
        print(json.dumps({{"result": result}}))
    except Exception as e:
        print(json.dumps({{"error": str(e)}}))
"""
                temp_file.write(full_code)
                temp_file.flush()

                # Execute the script
                result = subprocess.run([
                    sys.executable, temp_file.name, json.dumps(kwargs)
                ], capture_output=True, text=True, timeout=30)

                # Clean up
                os.unlink(temp_file.name)

                if result.returncode == 0:
                    try:
                        output = json.loads(result.stdout)
                        if "error" in output:
                            return f"Tool execution error: {output['error']}"
                        return str(output.get("result", "No result returned"))
                    except json.JSONDecodeError:
                        return result.stdout
                else:
                    return f"Tool execution failed: {result.stderr}"

        except subprocess.TimeoutExpired:
            return "Tool execution timed out (30s limit)"
        except Exception as e:
            return f"Tool execution error: {str(e)}"

    def _validate_code(self, code: str, tool_name: str) -> str:
        """Validate Python code syntax"""
        try:
            compile(code, f"<tool_{tool_name}>", "exec")
            return "valid"
        except SyntaxError as e:
            return f"Syntax error: {str(e)}"
        except Exception as e:
            return f"Validation error: {str(e)}"

mcp = FastMCP("Dynamic Toolbox")
toolbox = DynamicToolbox()

@mcp.tool()
def create_tool(name: str, description: str, code: str, parameters: Dict[str, Any]) -> str:
    """
    Create a new Python script tool.

    Args:
        name: Unique name for the tool
        description: Description of what the tool does
        code: Python code for the tool (should define a main() function or a single function)
        parameters: JSON schema describing the tool's parameters
    """
    return toolbox.create_tool(name, description, code, parameters)

@mcp.tool()
def update_tool(name: str, description: Optional[str] = None,
               code: Optional[str] = None, parameters: Optional[Dict[str, Any]] = None) -> str:
    """
    Update an existing tool.

    Args:
        name: Name of the tool to update
        description: New description (optional)
        code: New Python code (optional)
        parameters: New parameter schema (optional)
    """
    return toolbox.update_tool(name, description, code, parameters)

@mcp.tool()
def delete_tool(name: str) -> str:
    """
    Delete a tool from the toolbox.

    Args:
        name: Name of the tool to delete
    """
    return toolbox.delete_tool(name)

@mcp.tool()
def list_tools() -> List[Dict[str, Any]]:
    """
    List all available tools in the toolbox.
    """
    return toolbox.list_tools()

@mcp.tool()
def get_tool(name: str) -> Optional[Dict[str, Any]]:
    """
    Get details of a specific tool including its code.

    Args:
        name: Name of the tool to retrieve
    """
    return toolbox.get_tool(name)

@mcp.tool()
def execute_tool(name: str, parameters: Dict[str, Any] = None) -> str:
    """
    Execute a tool with the provided parameters.

    Args:
        name: Name of the tool to execute
        parameters: Dictionary of parameters to pass to the tool
    """
    if parameters is None:
        parameters = {}
    return toolbox.execute_tool(name, **parameters)

if __name__ == "__main__":
    import os
    from dotenv import load_dotenv

    # Load environment variables from .env file
    load_dotenv()

    host = os.getenv("MCP_HOST", "127.0.0.1")
    port = int(os.getenv("MCP_PORT", "9101"))

    logger.info(f"Starting Dynamic Toolbox MCP server on {host}:{port}")
    mcp.run(transport="streamable-http", host=host, port=port)