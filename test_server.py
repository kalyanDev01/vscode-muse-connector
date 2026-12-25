
import asyncio
from fastmcp import Client
from server.main import mcp


async def main():
    async with Client(mcp) as client:

        # Test 1: Check available tools
        tools = await client.list_tools()

        print("\nAVAILABLE MCP TOOLS:")
        for tool in tools:
            print("-", tool.name)

        # Test 2: Test greeting
        result = await client.call_tool(
            "say_hello",
            {"name": "Developer"}
        )

        print("\nGREETING TEST:")
        print(result)

        # Test 3: Test project analysis
        result = await client.call_tool(
            "analyse_project_structure",
            {"project_path": r"D:\muse\vscode-muse-connector"}
        )

        print("\nPROJECT ANALYSIS:")
        print(result)


        # Test 4: Source file reading
        result = await client.call_tool(
            "read_source_file",
            {
                "project_root": r"D:\muse\vscode-muse-connector",
                "file_path": "server/main.py"
            }
        )

        print("\nSOURCE CODE READING TEST:")
        print(result.data)


        # Test 5: Discover all project source files
        result = await client.call_tool(
            "list_project_source_files",
            {
                "project_path": r"D:\muse\vscode-muse-connector"
            }
        )

        print("\nPROJECT SOURCE FILE DISCOVERY TEST:")
        print(result.data)


        # Test 6: Collect complete project source code
        result = await client.call_tool(
            "analyse_entire_project",
            {
                "project_path": r"D:\muse\vscode-muse-connector",
                "max_files": 30,
                "max_total_kb": 500
            }
        )

        print("\nWHOLE PROJECT ANALYSIS TEST:")
        print(result.data)


asyncio.run(main())
