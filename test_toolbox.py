#!/usr/bin/env python3
"""
Test script for the Dynamic Toolbox MCP server
"""

import json
import subprocess
import time
import sys
from pathlib import Path

def test_tool_creation():
    """Test creating a simple tool"""
    test_code = '''
def main(x, y):
    """Add two numbers"""
    return x + y
'''

    parameters = {
        "type": "object",
        "properties": {
            "x": {"type": "number", "description": "First number"},
            "y": {"type": "number", "description": "Second number"}
        },
        "required": ["x", "y"]
    }

    print("Testing tool creation...")
    from dynamic_toolbox_mcp import DynamicToolbox

    toolbox = DynamicToolbox()
    result = toolbox.create_tool("add_numbers", "Add two numbers together", test_code, parameters)
    print(f"Create result: {result}")

    # Test execution
    exec_result = toolbox.execute_tool("add_numbers", x=5, y=3)
    print(f"Execution result: {exec_result}")

    # Test listing
    tools = toolbox.list_tools()
    print(f"Available tools: {json.dumps(tools, indent=2)}")

    return "add_numbers" in [tool['name'] for tool in tools]

def test_file_tool():
    """Test creating a file manipulation tool"""
    test_code = '''
import os

def main(filename, content):
    """Write content to a file"""
    with open(filename, 'w') as f:
        f.write(content)
    return f"Wrote {len(content)} characters to {filename}"
'''

    parameters = {
        "type": "object",
        "properties": {
            "filename": {"type": "string", "description": "Name of file to write"},
            "content": {"type": "string", "description": "Content to write"}
        },
        "required": ["filename", "content"]
    }

    from dynamic_toolbox_mcp import DynamicToolbox
    toolbox = DynamicToolbox()

    result = toolbox.create_tool("write_file", "Write content to a file", test_code, parameters)
    print(f"File tool create result: {result}")

    # Test execution
    exec_result = toolbox.execute_tool("write_file", filename="test_output.txt", content="Hello from toolbox!")
    print(f"File tool execution result: {exec_result}")

    # Verify file was created
    if Path("test_output.txt").exists():
        with open("test_output.txt", "r") as f:
            content = f.read()
        print(f"File content: {content}")
        Path("test_output.txt").unlink()  # Clean up
        return True
    return False

if __name__ == "__main__":
    print("Starting Dynamic Toolbox tests...")

    try:
        success1 = test_tool_creation()
        print(f"Basic tool test: {'PASSED' if success1 else 'FAILED'}")

        success2 = test_file_tool()
        print(f"File tool test: {'PASSED' if success2 else 'FAILED'}")

        if success1 and success2:
            print("\nAll tests PASSED!")
        else:
            print("\nSome tests FAILED!")
            sys.exit(1)

    except Exception as e:
        print(f"Test error: {e}")
        sys.exit(1)