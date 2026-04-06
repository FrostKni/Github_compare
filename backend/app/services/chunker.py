import hashlib
import uuid
import ast
from typing import List, Optional
from app.core.models import CodeChunk, ChunkType, LANGUAGE_MAP, SKIP_PATTERNS, PRIORITY_EXTENSIONS
from app.core.logging import get_logger

logger = get_logger(__name__)

MAX_CHUNK_LINES = 200
MIN_CHUNK_LINES = 5
TARGET_CHUNK_LINES = 80


def detect_language(file_path: str) -> str:
    ext = "." + file_path.rsplit(".", 1)[-1].lower() if "." in file_path else ""
    return LANGUAGE_MAP.get(ext, "unknown")


def should_skip(file_path: str) -> bool:
    parts = set(file_path.replace("\\", "/").split("/"))
    if parts & SKIP_PATTERNS:
        return True
    ext = "." + file_path.rsplit(".", 1)[-1].lower() if "." in file_path else ""
    return ext not in PRIORITY_EXTENSIONS


def compute_hash(content: str) -> str:
    return hashlib.sha256(content.encode()).hexdigest()


def estimate_tokens(text: str) -> int:
    return len(text) // 4


def _python_complexity(source: str) -> int:
    """Approximate McCabe complexity for Python via AST."""
    try:
        tree = ast.parse(source)
        complexity = 1
        for node in ast.walk(tree):
            if isinstance(node, (ast.If, ast.For, ast.While, ast.ExceptHandler,
                                  ast.With, ast.Assert, ast.comprehension)):
                complexity += 1
        return complexity
    except Exception:
        return 1


def _extract_python_chunks(source: str, file_path: str, repo_id: str) -> List[CodeChunk]:
    chunks = []
    try:
        tree = ast.parse(source)
        lines = source.splitlines()

        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue

            start = node.lineno - 1
            end = node.end_lineno
            chunk_lines = lines[start:end]
            content = "\n".join(chunk_lines)

            if len(chunk_lines) < MIN_CHUNK_LINES:
                continue
            if len(chunk_lines) > MAX_CHUNK_LINES:
                # Split oversized chunks into halves
                mid = len(chunk_lines) // 2
                for part_lines in [chunk_lines[:mid], chunk_lines[mid:]]:
                    part_content = "\n".join(part_lines)
                    chunks.append(_make_chunk(part_content, file_path, repo_id, "python",
                                               ChunkType.FUNCTION, node.name, start + 1, start + mid))
                continue

            chunk_type = ChunkType.CLASS if isinstance(node, ast.ClassDef) else ChunkType.FUNCTION
            docstring = ast.get_docstring(node) or ""
            imports = _extract_python_imports(tree)

            chunks.append(CodeChunk(
                chunk_id=str(uuid.uuid4()),
                repo_id=repo_id,
                file_path=file_path,
                language="python",
                chunk_type=chunk_type,
                name=node.name,
                content=content,
                start_line=start + 1,
                end_line=end,
                imports=imports[:10],
                docstring=docstring,
                complexity_score=_python_complexity(content),
                token_count=estimate_tokens(content),
                content_hash=compute_hash(content),
            ))
    except SyntaxError:
        pass

    return chunks or _sliding_window_chunks(source, file_path, repo_id, "python")


def _extract_python_imports(tree: ast.AST) -> List[str]:
    imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module)
    return list(dict.fromkeys(imports))


def _make_chunk(content: str, file_path: str, repo_id: str, language: str,
                chunk_type: ChunkType, name: str, start: int, end: int) -> CodeChunk:
    return CodeChunk(
        chunk_id=str(uuid.uuid4()),
        repo_id=repo_id,
        file_path=file_path,
        language=language,
        chunk_type=chunk_type,
        name=name,
        content=content,
        start_line=start,
        end_line=end,
        token_count=estimate_tokens(content),
        content_hash=compute_hash(content),
    )


def _sliding_window_chunks(source: str, file_path: str, repo_id: str, language: str) -> List[CodeChunk]:
    """Fallback: sliding window chunking with 20% overlap."""
    lines = source.splitlines()
    chunks = []
    step = TARGET_CHUNK_LINES
    overlap = max(1, step // 5)
    i = 0
    while i < len(lines):
        end = min(i + step, len(lines))
        chunk_lines = lines[i:end]
        if len(chunk_lines) >= MIN_CHUNK_LINES:
            content = "\n".join(chunk_lines)
            chunks.append(_make_chunk(content, file_path, repo_id, language,
                                       ChunkType.MODULE, f"chunk_{i}", i + 1, end))
        i += step - overlap
    return chunks


def chunk_file(content: str, file_path: str, repo_id: str) -> List[CodeChunk]:
    language = detect_language(file_path)

    if language == "python":
        return _extract_python_chunks(content, file_path, repo_id)

    # For all other languages: sliding window (AST via tree-sitter added in Phase 2)
    return _sliding_window_chunks(content, file_path, repo_id, language)
