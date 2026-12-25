
@mcp.tool()
def read_source_file(project_root: str, file_path: str) -> str:
    """
    Safely read a source code file inside the specified project.
    Only supported source files are allowed.
    """

    root = Path(project_root).resolve()
    requested_file = Path(file_path)

    if not root.exists() or not root.is_dir():
        return "Error: Invalid project directory."

    # Resolve relative paths against the project root.
    if not requested_file.is_absolute():
        requested_file = root / requested_file

    target = requested_file.resolve()

    # Prevent access outside the selected project.
    try:
        target.relative_to(root)
    except ValueError:
        return "Error: Access outside the project directory is not allowed."

    if not target.is_file():
        return "Error: Source file does not exist."

    supported_extensions = {
        ".java", ".py", ".js", ".jsx",
        ".ts", ".tsx", ".html", ".css",
        ".json", ".xml", ".sql", ".yaml", ".yml"
    }

    if target.suffix.lower() not in supported_extensions:
        return "Error: Unsupported file type."

    max_size = 200 * 1024

    if target.stat().st_size > max_size:
        return "Error: File exceeds the 200 KB read limit."

    try:
        content = target.read_text(encoding="utf-8")

        return (
            f"FILE: {target.name}\n"
            f"LANGUAGE: {target.suffix}\n"
            f"SIZE: {len(content.encode('utf-8'))} bytes\n\n"
            f"SOURCE CODE:\n{content}"
        )

    except UnicodeDecodeError:
        return "Error: File is not valid UTF-8 text."

    except OSError as error:
        return f"Error reading file: {error}"
