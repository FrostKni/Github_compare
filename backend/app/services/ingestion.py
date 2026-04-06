import asyncio
from typing import List, Tuple
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.models import CodeChunk, RepoMetadata
from app.core.logging import get_logger
from app.core.config import get_settings
from app.services.github_client import GitHubClient
from app.services.chunker import chunk_file, should_skip
from app.services.dependency_parser import parse_dependencies, Dependency
from app.db import models as db_models

logger = get_logger(__name__)
settings = get_settings()

MANIFEST_FILES = {"package.json", "requirements.txt", "pyproject.toml", "Cargo.toml", "go.mod"}


class IngestionService:
    def __init__(self, db: AsyncSession, github_token: str = None):
        self.db = db
        self.github = GitHubClient(token=github_token)

    async def ingest_repo(self, repo_db: db_models.Repository) -> Tuple[List[CodeChunk], List[Dependency]]:
        owner, name = GitHubClient.parse_repo_url(repo_db.github_url)
        branch = repo_db.branch or "main"

        logger.info("ingestion_start", repo=f"{owner}/{name}", branch=branch)

        # Fetch metadata
        meta = await self.github.get_repo_metadata(owner, name)
        contributors = await self.github.get_contributors(owner, name)

        repo_db.stars = meta.get("stargazers_count", 0)
        repo_db.forks = meta.get("forks_count", 0)
        repo_db.open_issues = meta.get("open_issues_count", 0)
        repo_db.language = meta.get("language", "")
        repo_db.license = (meta.get("license") or {}).get("spdx_id", "")
        repo_db.contributor_count = len(contributors)
        if meta.get("pushed_at"):
            repo_db.last_pushed_at = datetime.fromisoformat(meta["pushed_at"].replace("Z", "+00:00"))

        # Fetch file tree
        try:
            sha = await self.github.get_default_branch_sha(owner, name, branch)
        except Exception:
            sha = "HEAD"

        tree = await self.github.get_repo_tree(owner, name, sha)
        files = [f for f in tree if f.get("type") == "blob"]

        # Filter and prioritise
        files = [f for f in files if not should_skip(f["path"])]
        files = files[:settings.max_files_per_repo]

        repo_db.total_files = len(files)
        repo_db.ingested_at = datetime.now(timezone.utc)
        await self.db.flush()

        # Fetch file contents concurrently (batches of 20)
        all_chunks: List[CodeChunk] = []
        all_deps: List[Dependency] = []
        total_lines = 0

        batch_size = 20
        for i in range(0, len(files), batch_size):
            batch = files[i:i + batch_size]
            tasks = [self.github.get_file_content(owner, name, f["path"]) for f in batch]
            contents = await asyncio.gather(*tasks, return_exceptions=True)

            for file_info, content in zip(batch, contents):
                if isinstance(content, Exception) or content is None:
                    continue

                path = file_info["path"]
                filename = path.split("/")[-1]

                # Parse dependencies from manifest files
                if filename in MANIFEST_FILES:
                    deps = parse_dependencies(filename, content)
                    all_deps.extend(deps)

                # Chunk the file
                chunks = chunk_file(content, path, repo_db.id)
                all_chunks.extend(chunks)
                total_lines += content.count("\n")

        repo_db.total_lines = total_lines

        # Persist chunks to DB
        for chunk in all_chunks:
            db_chunk = db_models.Chunk(
                id=chunk.chunk_id,
                repo_id=repo_db.id,
                file_path=chunk.file_path,
                chunk_type=chunk.chunk_type.value,
                name=chunk.name,
                language=chunk.language,
                start_line=chunk.start_line,
                end_line=chunk.end_line,
                token_count=chunk.token_count,
                complexity_score=chunk.complexity_score,
                content_hash=chunk.content_hash,
            )
            self.db.add(db_chunk)

        # Persist dependencies
        for dep in all_deps:
            db_dep = db_models.Dependency(
                repo_id=repo_db.id,
                name=dep.name,
                version_pinned=dep.version_pinned,
                dep_type=dep.dep_type,
                license=dep.license,
            )
            self.db.add(db_dep)

        await self.db.flush()

        logger.info("ingestion_complete", repo=f"{owner}/{name}",
                    chunks=len(all_chunks), deps=len(all_deps))

        return all_chunks, all_deps
