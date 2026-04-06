import pytest
from app.services.github_client import GitHubClient


def test_parse_repo_url_standard():
    owner, repo = GitHubClient.parse_repo_url("https://github.com/owner/my-repo")
    assert owner == "owner"
    assert repo == "my-repo"


def test_parse_repo_url_with_git_suffix():
    owner, repo = GitHubClient.parse_repo_url("https://github.com/owner/my-repo.git")
    assert owner == "owner"
    assert repo == "my-repo"


def test_parse_repo_url_with_trailing_slash():
    owner, repo = GitHubClient.parse_repo_url("https://github.com/owner/my-repo/")
    assert owner == "owner"
    assert repo == "my-repo"


def test_parse_repo_url_invalid():
    with pytest.raises(ValueError):
        GitHubClient.parse_repo_url("https://github.com/owner")
