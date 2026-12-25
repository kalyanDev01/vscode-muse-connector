# Muse AI VS Code Connector

A local Model Context Protocol (MCP) server that exposes read-only project inspection tools for AI-assisted software development.

The connector allows compatible MCP clients to inspect project structure, discover source files, read source code, and collect project-wide source context.

## Features

- Analyse project directory structure.
- Discover source files.
- Read individual source files.
- Collect source code across a project.
- Exclude common generated and dependency directories.
- Block access to configured sensitive filenames and file patterns.
- Reject paths outside the selected project directory.
- Skip symbolic links during project scanning.
- Apply file-size and project collection limits.

## Requirements

- Python 3.10 or later.
- pip.
- A compatible MCP client.

## Installation

Clone the repository:

```bash
git clone https://github.com/kalyanDev01/vscode-muse-connector.git
cd vscode-muse-connector
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## Start the MCP Server

Run:

```bash
python server/main.py
```

The server uses FastMCP with the default STDIO transport.

A compatible MCP client must launch the server as a local process and communicate through standard input and output.

## Available MCP Tools

### 1. say_hello

Tests whether the connector is responding.

### 2. analyse_project_structure

Inspects the directory structure of a project.

Input:
- `project_path`: Absolute path to the project directory.

### 3. read_source_file

Reads an individual source file.

Inputs:
- `project_root`: Absolute path to the project directory.
- `file_path`: Path to the file relative to the project root.

### 4. list_project_source_files

Discovers source files within a project.

Input:
- `project_path`: Absolute path to the project directory.

### 5. analyse_entire_project

Collects source-file context across a project.

Inputs:
- `project_path`: Absolute path to the project directory.
- `max_files`: Maximum number of files to collect (default: 30; maximum: 100).
- `max_total_kb`: Maximum total collected size in KB (default: 500; maximum: 2000).

The tool collects source context. AI interpretation is performed by the compatible MCP client, not by this tool itself.

## Security

The connector includes several protective measures:

- Blocks configured sensitive filenames and patterns.
- Rejects paths outside the specified project root.
- Skips symbolic links.
- Excludes common generated and dependency directories.
- Limits individual file reads to 200 KB.
- Limits project-wide file collection.

**Important:** These safeguards are not a guarantee against every possible sensitive-file exposure. Review the source code and security controls before using the connector with confidential projects.

The current implementation is read-only. It does not provide tools to modify source files or execute terminal commands.

## Testing

Run the connector test script:

```bash
python test_server.py
```

Check Python syntax:

```bash
python -m py_compile server/main.py
```

Check installed dependencies:

```bash
python -m pip check
```

## Current Limitations

- Uses local STDIO transport.
- Requires an MCP-compatible client.
- Does not automatically detect the active VS Code workspace.
- Does not automatically access the currently selected editor file.
- Does not provide remote hosting or an HTTPS MCP endpoint.
- Does not modify project files or execute terminal commands.

## License

To be determined.
