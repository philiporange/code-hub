"""Tests for scan persistence, metadata hardening, GitHub URL parsing and indexing."""
import json

import pytest


@pytest.fixture
def db_tables():
    """Create all tables in the isolated test database."""
    from code_hub.models import create_tables
    create_tables()


def _make_project(base, name, metadata=None):
    from code_hub.scanner import ProjectScanner

    path = base / name
    path.mkdir()
    (path / "main.py").write_text("print('hello')\nprint('world')\n")
    if metadata is not None:
        (path / "METADATA.json").write_text(json.dumps(metadata))
    return ProjectScanner(base_path=base).scan_project(path)


@pytest.mark.parametrize("url,expected", [
    ("git@github.com:user/repo.git", "user/repo"),
    ("git@github.com:user/user.github.io.git", "user/user.github.io"),
    ("https://github.com/user/repo", "user/repo"),
    ("https://github.com/user/repo.git", "user/repo"),
    ("https://github.com/user/repo/", "user/repo"),
    ("https://github.com/user/user.github.io.git", "user/user.github.io"),
    ("ssh://git@github.com/user/repo.git", "user/repo"),
    ("https://gitlab.com/user/repo.git", None),
    ("git@gitlab.com:user/repo.git", None),
])
def test_parse_github_name(url, expected):
    from code_hub.scanner import parse_github_name
    assert parse_github_name(url) == expected


def test_save_to_database_tolerates_awkward_metadata(tmp_path, db_tables):
    from code_hub.generator import DocumentationGenerator
    from code_hub.models import Keyword, Module

    metadata = {
        "short_description": None,
        "primary_language": "Python",
        "languages": ["Python", "python", 3],
        "keywords": ["CLI", 42, None, "tools"],
        "modules": [
            {"name": "main", "path": "main.py", "description": None},
            {"name": None, "path": "bad.py"},
        ],
    }
    scanned = _make_project(tmp_path, "awkward", metadata)
    project = DocumentationGenerator().save_to_database(scanned)

    assert project.short_description == ""
    assert project.primary_language == "python"
    assert project.get_languages() == ["python"]
    modules = list(Module.select().where(Module.project == project))
    assert [(m.path, m.description) for m in modules] == [("main.py", "")]
    assert Keyword.get(Keyword.name == "cli").count == 1
    assert Keyword.get(Keyword.name == "tools").count == 1


def test_save_to_database_sets_primary_language_without_metadata(tmp_path, db_tables):
    from code_hub.generator import DocumentationGenerator

    scanned = _make_project(tmp_path, "nometa")
    project = DocumentationGenerator().save_to_database(scanned)
    assert project.primary_language == "python"


def test_save_scan_records_loc_history(tmp_path, db_tables):
    from code_hub.generator import DocumentationGenerator
    from code_hub.models import LOCHistory

    scanned = _make_project(tmp_path, "scanme")
    generator = DocumentationGenerator()

    project, old_loc = generator.save_scan(scanned)
    assert old_loc is None
    assert LOCHistory.select().where(LOCHistory.project == project).count() == 1

    _, old_loc = generator.save_scan(scanned)
    assert old_loc == project.lines_of_code
    assert LOCHistory.select().where(LOCHistory.project == project).count() == 1


class FakeVectorStore:
    def __init__(self):
        self.calls = []

    def add_project(self, **kwargs):
        self.calls.append("add_project")

    def add_module(self, **kwargs):
        self.calls.append("add_module")

    def delete_modules_for_project(self, project_id):
        self.calls.append("delete_modules")


def test_index_project_does_not_bump_updated_at(tmp_path, db_tables):
    from code_hub.generator import DocumentationGenerator
    from code_hub.indexer import Indexer
    from code_hub.models import Project

    scanned = _make_project(tmp_path, "indexme", {
        "short_description": "demo",
        "modules": [{"name": "main", "path": "main.py"}],
    })
    project = DocumentationGenerator().save_to_database(scanned)

    vs = FakeVectorStore()
    Indexer(vector_store=vs).index_project(project)

    fresh = Project.get_by_id(project.id)
    assert fresh.indexed_at >= fresh.updated_at
    assert vs.calls.index("delete_modules") < vs.calls.index("add_module")
