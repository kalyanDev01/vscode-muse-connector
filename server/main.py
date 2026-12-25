
from pathlib import Path
from fastmcp import FastMCP

# Create the MCP server first
mcp = FastMCP(name="Muse AI VS Code Connector")

IGNORED_FILES = {
    ".env",
    ".env.local",
    ".env.development",
    ".env.production",
    ".env.test",
    "credentials.json",
    "secrets.json",
    "id_rsa",
    "id_ed25519"
}

IGNORED_DIRECTORIES = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".idea",
    "dist",
    "build",
    ".pytest_cache",
    ".mypy_cache"
}


def get_safe_project_files(root: Path):
    """Find project files and directories without following symbolic links."""

    import os

    root = root.resolve()

    for current_dir, directories, filenames in os.walk(
        root,
        topdown=True,
        followlinks=False
    ):
        current_path = Path(current_dir)

        directories[:] = [
            name for name in directories
            if name not in IGNORED_DIRECTORIES
            and not (current_path / name).is_symlink()
        ]

        for directory in directories:
            yield current_path / directory

        for filename in filenames:
            file_path = current_path / filename

            if (
                not file_path.is_symlink()
                and filename.lower() not in IGNORED_FILES
            ):
                yield file_path

@mcp.tool()
def say_hello(name: str) -> str:
    """Welcome a developer."""
    return f"Hello {name}! Muse AI connector is working."


@mcp.tool()
def analyse_project_structure(project_path: str) -> str:
    """Analyse a project directory and display its folders and files."""

    root = Path(project_path).resolve()

    if not root.exists():
        return f"Error: Project path does not exist: {root}"

    if not root.is_dir():
        return f"Error: Not a directory: {root}"

    ignored = {
        ".git", ".venv", "venv", "node_modules",
        "__pycache__", ".idea", "dist", "build"
    }

    lines = [f"Project: {root}", ""]

    for path in sorted(get_safe_project_files(root)):
        if any(part in ignored for part in path.relative_to(root).parts):
            continue

        relative = path.relative_to(root)
        depth = len(relative.parts) - 1
        indent = "    " * depth

        if path.is_dir():
            lines.append(f"{indent}[DIR]  {path.name}")
        else:
            lines.append(f"{indent}[FILE] {path.name}")

    return "\n".join(lines[:500])


@mcp.tool()
def read_source_file(project_root: str, file_path: str) -> str:
    """Safely read a source code file inside the specified project."""

    root = Path(project_root).resolve()
    requested_file = Path(file_path)

    if not root.exists() or not root.is_dir():
        return "Error: Invalid project directory."

    if not requested_file.is_absolute():
        requested_file = root / requested_file

    target = requested_file.resolve()

    try:
        target.relative_to(root)
    except ValueError:
        return "Error: Access outside the project directory is not allowed."

    if target.name.lower() in IGNORED_FILES:
        return "Error: Access to sensitive files is not allowed."

    if not target.is_file():
        return "Error: Source file does not exist."

    supported_extensions = {
        ".java", ".py", ".js", ".jsx",
        ".ts", ".tsx", ".html", ".css",
        ".json", ".xml", ".sql", ".yaml", ".yml"
    }

    if target.suffix.lower() not in supported_extensions:
        return "Error: Unsupported file type."

    if target.stat().st_size > 200 * 1024:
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


@mcp.tool()
def list_project_source_files(project_path: str) -> str:
    """Find supported source files throughout a project."""

    root = Path(project_path).resolve()

    if not root.exists() or not root.is_dir():
        return "Error: Invalid project directory."

    ignored = {
        ".git", ".venv", "venv", "node_modules",
        "__pycache__", ".idea", "dist", "build",
        ".pytest_cache", ".mypy_cache"
    }

    supported_extensions = {
        ".java", ".py", ".js", ".jsx",
        ".ts", ".tsx", ".html", ".css",
        ".json", ".xml", ".sql", ".yaml", ".yml"
    }

    results = []

    for path in sorted(get_safe_project_files(root)):

        relative = path.relative_to(root)

        if any(part in ignored for part in relative.parts):
            continue

        if path.is_file() and path.suffix.lower() in supported_extensions:
            results.append(
                f"{relative} ({path.stat().st_size} bytes)"
            )

        if len(results) >= 500:
            break

    if not results:
        return "No supported source files found."

    return (
        f"PROJECT: {root}\n"
        f"TOTAL SOURCE FILES: {len(results)}\n\n"
        + "\n".join(results)
    )


@mcp.tool()
def analyse_entire_project(
    project_path: str,
    max_files: int = 30,
    max_total_kb: int = 500
) -> str:
    """Collect source code from a project for AI-assisted analysis."""

    root = Path(project_path).resolve()

    if not root.exists() or not root.is_dir():
        return "Error: Invalid project directory."

    if not 1 <= max_files <= 100:
        return "Error: max_files must be between 1 and 100."

    if not 1 <= max_total_kb <= 2000:
        return "Error: max_total_kb must be between 1 and 2000."

    ignored = {
        ".git", ".venv", "venv", "node_modules",
        "__pycache__", ".idea", "dist", "build",
        ".pytest_cache", ".mypy_cache"
    }

    supported_extensions = {
        ".java", ".py", ".js", ".jsx",
        ".ts", ".tsx", ".html", ".css",
        ".json", ".xml", ".sql", ".yaml", ".yml"
    }

    max_total_bytes = max_total_kb * 1024
    total_bytes = 0
    processed_files = 0
    output = [f"PROJECT CONTEXT: {root}\n"]

    for path in sorted(get_safe_project_files(root)):

        relative = path.relative_to(root)

        if any(part in ignored for part in relative.parts):
            continue

        if not path.is_file() or path.suffix.lower() not in supported_extensions:
            continue

        if processed_files >= max_files:
            output.append("\nLIMIT REACHED: Maximum file count reached.")
            break

        try:
            size = path.stat().st_size

            if size > max_total_bytes - total_bytes:
                output.append(
                    f"\nSKIPPED: {relative} (project size limit reached)"
                )
                continue

            content = path.read_text(encoding="utf-8")

            output.append(
                f"\n{'=' * 60}\n"
                f"FILE: {relative}\n"
                f"{'=' * 60}\n"
                f"{content}\n"
            )

            total_bytes += len(content.encode("utf-8"))
            processed_files += 1

        except (OSError, UnicodeDecodeError):
            output.append(f"\nSKIPPED: {relative} (unable to read file)")

    output.insert(
        1,
        f"FILES INCLUDED: {processed_files}\n"
        f"TOTAL SIZE: {total_bytes / 1024:.2f} KB\n"
    )

    return "\n".join(output)


if __name__ == "__main__":
    mcp.run()
