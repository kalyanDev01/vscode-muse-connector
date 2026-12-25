import fnmatch
import os
from pathlib import Path

from fastmcp import FastMCP
from pathspec import PathSpec

# Create the MCP server first
mcp = FastMCP(name="Muse AI VS Code Connector")

IGNORED_FILES = {
    ".env",
    "credentials.json",
    "secrets.json",
    "id_rsa",
    "id_ed25519",
    "id_ecdsa",
    "id_dsa",
    ".netrc",
    ".npmrc",
    ".pypirc",
    ".git-credentials",
    "known_hosts",
    "authorized_keys",
    "terraform.tfstate",
}


SENSITIVE_FILE_PATTERNS = (
    ".env.*",
    "*.pem",
    "*.key",
    "*.p12",
    "*.pfx",
    "*.keystore",
    "*.jks",
    "*secret*",
    "*credential*",
    "*password*",
    "*token*"
)


def is_sensitive_file(filename: str) -> bool:
    """Check whether a filename matches sensitive-file rules."""

    filename = filename.lower()

    if filename in IGNORED_FILES:
        return True

    return any(
        fnmatch.fnmatch(filename, pattern)
        for pattern in SENSITIVE_FILE_PATTERNS
    )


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
    ".mypy_cache",
    ".ssh",
    ".aws",
    ".azure",
    ".gnupg",
    ".terraform",
}

def load_gitignore_patterns(
    root: Path
) -> list[tuple[Path, PathSpec]]:
    """Load root and nested Git ignore files."""

    all_patterns = []

    for current_dir, directories, filenames in os.walk(
        root,
        topdown=True,
        followlinks=False
    ):
        current_path = Path(current_dir)

        directories[:] = [
            name for name in directories
            if name.lower() not in IGNORED_DIRECTORIES
            and not (current_path / name).is_symlink()
        ]

        if ".gitignore" not in filenames:
            continue

        gitignore_path = current_path / ".gitignore"

        try:
            lines = gitignore_path.read_text(
                encoding="utf-8"
            ).splitlines()

            spec = PathSpec.from_lines("gitignore", lines)
            all_patterns.append((current_path, spec))

        except (OSError, UnicodeDecodeError):
            continue

    return all_patterns


def is_gitignored(
    path: Path,
    root: Path,
    patterns: list[tuple[Path, PathSpec]]
) -> bool:
    """Check ignore rules from the root and nested directories."""

    for ignore_dir, spec in patterns:
        try:
            relative_path = path.relative_to(ignore_dir).as_posix()
        except ValueError:
            continue

        if path.is_dir():
            relative_path += "/"

        if spec.match_file(relative_path):
            return True

    return False

def get_safe_project_files(root: Path):
    """Find project files and directories without following symbolic links."""

    root = root.resolve()
    gitignore_patterns = load_gitignore_patterns(root)

    for current_dir, directories, filenames in os.walk(
        root,
        topdown=True,
        followlinks=False
    ):
        current_path = Path(current_dir)

        directories[:] = [
            name for name in directories
            if name.lower() not in IGNORED_DIRECTORIES
            and not (current_path / name).is_symlink()
            and not is_gitignored(
                current_path / name,
                root,
                gitignore_patterns
            )
        ]

        for directory in directories:
            yield current_path / directory

        for filename in filenames:
            file_path = current_path / filename

            if (
                not file_path.is_symlink()
                and not is_sensitive_file(filename)
                and not is_gitignored(
                    file_path,
                    root,
                    gitignore_patterns
                )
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

    

    lines = [f"Project: {root}", ""]

    for path in get_safe_project_files(root):
        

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

    if is_sensitive_file(target.name):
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

    

    supported_extensions = {
        ".java", ".py", ".js", ".jsx",
        ".ts", ".tsx", ".html", ".css",
        ".json", ".xml", ".sql", ".yaml", ".yml"
    }

    results = []

    for path in get_safe_project_files(root):

        relative = path.relative_to(root)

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

    

    supported_extensions = {
        ".java", ".py", ".js", ".jsx",
        ".ts", ".tsx", ".html", ".css",
        ".json", ".xml", ".sql", ".yaml", ".yml"
    }

    max_total_bytes = max_total_kb * 1024
    total_bytes = 0
    processed_files = 0
    output = [f"PROJECT CONTEXT: {root}\n"]

    for path in get_safe_project_files(root):

        relative = path.relative_to(root)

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
