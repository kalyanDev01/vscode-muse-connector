import pytest

from server.main import is_sensitive_file, read_source_file


@pytest.mark.parametrize(
    "filename",
    [
        ".env",
        ".env.development.local",
        "credentials.json",
        "private.key",
        "server.pem",
        "database.p12",
        "auth_token.txt",
        "user_password.txt",
        "id_ecdsa",
        "id_dsa",
        ".netrc",
        ".npmrc",
        ".pypirc",
        ".git-credentials",
        "known_hosts",
        "authorized_keys",
        "terraform.tfstate",
    ],
)
def test_sensitive_files_are_detected(filename):
    assert is_sensitive_file(filename) is True


@pytest.mark.parametrize(
    "filename",
    [
        "app.py",
        "main.java",
        "README.md",
        "config.json",
    ],
)
def test_normal_files_are_allowed(filename):
    assert is_sensitive_file(filename) is False


def test_sensitive_file_read_is_blocked(tmp_path):
    secret_file = tmp_path / "credentials.json"
    secret_file.write_text("dummy-secret", encoding="utf-8")

    result = read_source_file(
        str(tmp_path),
        "credentials.json",
    )

    assert result == "Error: Access to sensitive files is not allowed."

@pytest.mark.parametrize(
    "filename",
    [
        ".netrc",
        ".npmrc",
        ".pypirc",
        ".git-credentials",
        "id_ecdsa",
        "terraform.tfstate",
    ],
)
def test_additional_sensitive_files_cannot_be_read(tmp_path, filename):
    secret_file = tmp_path / filename
    secret_file.write_text("dummy-secret", encoding="utf-8")

    result = read_source_file(str(tmp_path), filename)

    assert result == "Error: Access to sensitive files is not allowed."


def test_path_traversal_is_blocked(tmp_path):
    project = tmp_path / "project"
    project.mkdir()

    outside_file = tmp_path / "outside.txt"
    outside_file.write_text("outside data", encoding="utf-8")

    result = read_source_file(
        str(project),
        "../outside.txt",
    )

    assert result == "Error: Access outside the project directory is not allowed."

from server.main import get_safe_project_files


def test_ignored_directories_are_excluded(tmp_path):
    (tmp_path / "app.py").write_text(
        "print('hello')",
        encoding="utf-8",
    )

    for directory in [
            ".git",
            ".venv",
            "node_modules",
            ".ssh",
            ".aws",
            ".azure",
            ".gnupg",
            ".terraform",
        ]:
        ignored = tmp_path / directory
        ignored.mkdir()
        (ignored / "hidden.py").write_text(
            "print('hidden')",
            encoding="utf-8",
        )

    discovered_files = list(get_safe_project_files(tmp_path))

    discovered_names = [
        path.name for path in discovered_files
    ]

    assert "app.py" in discovered_names
    assert "hidden.py" not in discovered_names

def test_symbolic_links_are_excluded(tmp_path):
    project = tmp_path / "project"
    external = tmp_path / "external"

    project.mkdir()
    external.mkdir()

    (project / "app.py").write_text(
        "print('safe')",
        encoding="utf-8",
    )

    (external / "secret.py").write_text(
        "print('external')",
        encoding="utf-8",
    )

    link = project / "external_link"

    try:
        link.symlink_to(external, target_is_directory=True)
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"Symbolic links unavailable: {exc}")

    discovered = list(get_safe_project_files(project))
    discovered_paths = [path.resolve() for path in discovered]

    assert (project / "app.py").resolve() in discovered_paths
    assert (external / "secret.py").resolve() not in discovered_paths