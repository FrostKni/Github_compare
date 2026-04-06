import asyncio
import base64
from typing import List, Optional
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from app.core.logging import get_logger
from app.core.config import get_settings

logger = get_logger(__name__)
settings = get_settings()

GITHUB_API = "https://api.github.com"


class RateLimitError(Exception):
    pass


class GitHubClient:
    def __init__(self, token: Optional[str] = None):
        self.token = token or settings.github_token
        self.headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.token:
            self.headers["Authorization"] = f"Bearer {self.token}"

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(min=1, max=64),
        retry=retry_if_exception_type(RateLimitError),
    )
    async def _get(self, url: str, params: dict = None) -> dict:
        async with httpx.AsyncClient(headers=self.headers, timeout=30) as client:
            resp = await client.get(url, params=params)

            remaining = int(resp.headers.get("X-RateLimit-Remaining", 1))
            if resp.status_code == 403 and remaining == 0:
                reset_at = int(resp.headers.get("X-RateLimit-Reset", 0))
                wait_secs = max(reset_at - asyncio.get_event_loop().time(), 1)
                logger.warning("github_rate_limit", wait_seconds=wait_secs)
                await asyncio.sleep(min(wait_secs, 60))
                raise RateLimitError("GitHub rate limit hit")

            resp.raise_for_status()
            return resp.json()

    async def get_repo_metadata(self, owner: str, repo: str) -> dict:
        return await self._get(f"{GITHUB_API}/repos/{owner}/{repo}")

    async def get_repo_tree(self, owner: str, repo: str, sha: str = "HEAD") -> List[dict]:
        data = await self._get(
            f"{GITHUB_API}/repos/{owner}/{repo}/git/trees/{sha}",
            params={"recursive": "1"},
        )
        return data.get("tree", [])

    async def get_file_content(self, owner: str, repo: str, path: str) -> Optional[str]:
        try:
            data = await self._get(f"{GITHUB_API}/repos/{owner}/{repo}/contents/{path}")
            if data.get("encoding") == "base64":
                return base64.b64decode(data["content"]).decode("utf-8", errors="replace")
            return data.get("content", "")
        except Exception as e:
            logger.warning("file_fetch_failed", path=path, error=str(e))
            return None

    async def get_contributors(self, owner: str, repo: str) -> List[dict]:
        try:
            return await self._get(f"{GITHUB_API}/repos/{owner}/{repo}/contributors", params={"per_page": 100})
        except Exception:
            return []

    async def get_default_branch_sha(self, owner: str, repo: str, branch: str = "main") -> str:
        data = await self._get(f"{GITHUB_API}/repos/{owner}/{repo}/branches/{branch}")
        return data["commit"]["sha"]

    @staticmethod
    def parse_repo_url(url: str) -> tuple[str, str]:
        """Extract owner and repo name from GitHub URL."""
        url = url.rstrip("/").replace(".git", "")
        parts = url.split("github.com/")[-1].split("/")
        if len(parts) < 2:
            raise ValueError(f"Invalid GitHub URL: {url}")
        return parts[0], parts[1]
