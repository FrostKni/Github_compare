import pytest
from app.services.dependency_parser import (
    parse_package_json, parse_requirements_txt,
    parse_pyproject_toml, parse_cargo_toml, parse_dependencies,
)


def test_parse_package_json():
    content = '''{
  "dependencies": {"express": "^4.18.0", "axios": "1.6.0"},
  "devDependencies": {"jest": "^29.0.0"},
  "peerDependencies": {"react": ">=18.0.0"}
}'''
    deps = parse_package_json(content)
    names = {d.name: d for d in deps}
    assert "express" in names
    assert names["express"].dep_type == "direct"
    assert names["jest"].dep_type == "dev"
    assert names["react"].dep_type == "peer"


def test_parse_requirements_txt():
    content = """
# comment
requests==2.31.0
flask>=2.3.0
numpy
"""
    deps = parse_requirements_txt(content)
    names = {d.name: d for d in deps}
    assert "requests" in names
    assert names["requests"].version_pinned == "2.31.0"
    assert "flask" in names
    assert "numpy" in names


def test_parse_pyproject_toml():
    content = """
[tool.poetry.dependencies]
python = "^3.11"
fastapi = "^0.111.0"
pydantic = "^2.0"

[tool.poetry.dev-dependencies]
pytest = "^8.0"
"""
    deps = parse_pyproject_toml(content)
    names = {d.name: d for d in deps}
    assert "fastapi" in names
    assert names["fastapi"].dep_type == "direct"
    assert "pytest" in names
    assert names["pytest"].dep_type == "dev"
    assert "python" not in names  # python itself should be excluded


def test_parse_cargo_toml():
    content = """
[dependencies]
serde = { version = "1.0", features = ["derive"] }
tokio = "1.38"

[dev-dependencies]
mockall = "0.12"
"""
    deps = parse_cargo_toml(content)
    names = {d.name: d for d in deps}
    assert "serde" in names
    assert "tokio" in names
    assert names["tokio"].version_pinned == "1.38"
    assert "mockall" in names
    assert names["mockall"].dep_type == "dev"


def test_parse_dependencies_dispatcher():
    content = '{"dependencies": {"lodash": "4.17.21"}}'
    deps = parse_dependencies("package.json", content)
    assert len(deps) == 1
    assert deps[0].name == "lodash"


def test_parse_dependencies_unknown_file():
    deps = parse_dependencies("unknown.lock", "content")
    assert deps == []
