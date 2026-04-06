import pytest
from app.services.chunker import chunk_file, should_skip, detect_language, compute_hash


def test_detect_language():
    assert detect_language("main.py") == "python"
    assert detect_language("index.ts") == "typescript"
    assert detect_language("server.go") == "go"
    assert detect_language("unknown.xyz") == "unknown"


def test_should_skip():
    assert should_skip("node_modules/lodash/index.js") is True
    assert should_skip("vendor/pkg/main.go") is True
    assert should_skip("src/main.py") is False
    assert should_skip("lib/utils.ts") is False


def test_chunk_python_functions():
    source = '''
def add(a, b):
    """Add two numbers."""
    return a + b

def subtract(a, b):
    return a - b

class Calculator:
    def multiply(self, a, b):
        return a * b
'''
    chunks = chunk_file(source, "calc.py", "repo_1")
    names = [c.name for c in chunks]
    assert "add" in names
    assert "subtract" in names
    assert "Calculator" in names


def test_chunk_python_imports():
    source = '''
import os
import sys
from pathlib import Path

def main():
    return Path.cwd()
'''
    chunks = chunk_file(source, "main.py", "repo_1")
    func_chunks = [c for c in chunks if c.name == "main"]
    assert len(func_chunks) == 1
    assert "pathlib" in func_chunks[0].imports or "os" in func_chunks[0].imports


def test_chunk_non_python_sliding_window():
    source = "\n".join([f"line {i}" for i in range(200)])
    chunks = chunk_file(source, "file.ts", "repo_1")
    assert len(chunks) > 1
    # Verify overlap — lines should be covered
    all_content = " ".join(c.content for c in chunks)
    assert "line 0" in all_content
    assert "line 199" in all_content


def test_content_hash_deterministic():
    content = "def foo(): pass"
    assert compute_hash(content) == compute_hash(content)


def test_chunk_small_file_not_split():
    source = "def tiny():\n    return 1\n"
    chunks = chunk_file(source, "tiny.py", "repo_1")
    assert len(chunks) == 1
    assert chunks[0].name == "tiny"
