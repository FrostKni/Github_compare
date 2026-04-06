import uuid
from datetime import datetime
from sqlalchemy import String, Integer, Text, Boolean, ForeignKey, DateTime, Numeric, BigInteger
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from app.db.database import Base


def gen_uuid():
    return str(uuid.uuid4())


class Comparison(Base):
    __tablename__ = "comparisons"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    status: Mapped[str] = mapped_column(String(20), default="pending")
    config: Mapped[dict] = mapped_column(JSONB, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text)

    repositories: Mapped[list["Repository"]] = relationship(back_populates="comparison", cascade="all, delete-orphan")
    analysis_results: Mapped[list["AnalysisResult"]] = relationship(back_populates="comparison", cascade="all, delete-orphan")
    report: Mapped["ComparisonReport | None"] = relationship(back_populates="comparison", cascade="all, delete-orphan")


class Repository(Base):
    __tablename__ = "repositories"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    comparison_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("comparisons.id", ondelete="CASCADE"))
    github_url: Mapped[str] = mapped_column(Text, nullable=False)
    alias: Mapped[str | None] = mapped_column(String(100))
    branch: Mapped[str] = mapped_column(String(100), default="main")
    stars: Mapped[int | None] = mapped_column(Integer)
    forks: Mapped[int | None] = mapped_column(Integer)
    open_issues: Mapped[int | None] = mapped_column(Integer)
    language: Mapped[str | None] = mapped_column(String(50))
    license: Mapped[str | None] = mapped_column(String(100))
    last_pushed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    contributor_count: Mapped[int | None] = mapped_column(Integer)
    total_files: Mapped[int | None] = mapped_column(Integer)
    total_lines: Mapped[int | None] = mapped_column(Integer)
    ingested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    comparison: Mapped["Comparison"] = relationship(back_populates="repositories")
    chunks: Mapped[list["Chunk"]] = relationship(back_populates="repository", cascade="all, delete-orphan")
    analysis_results: Mapped[list["AnalysisResult"]] = relationship(back_populates="repository")
    dependencies: Mapped[list["Dependency"]] = relationship(back_populates="repository", cascade="all, delete-orphan")


class Chunk(Base):
    __tablename__ = "chunks"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    repo_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("repositories.id", ondelete="CASCADE"))
    file_path: Mapped[str] = mapped_column(Text, nullable=False)
    chunk_type: Mapped[str | None] = mapped_column(String(20))
    name: Mapped[str | None] = mapped_column(Text)
    language: Mapped[str | None] = mapped_column(String(50))
    start_line: Mapped[int | None] = mapped_column(Integer)
    end_line: Mapped[int | None] = mapped_column(Integer)
    token_count: Mapped[int | None] = mapped_column(Integer)
    complexity_score: Mapped[int | None] = mapped_column(Integer)
    content_hash: Mapped[str | None] = mapped_column(String(64))
    qdrant_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False))

    repository: Mapped["Repository"] = relationship(back_populates="chunks")


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    comparison_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("comparisons.id", ondelete="CASCADE"))
    repo_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), ForeignKey("repositories.id"))
    dimension: Mapped[str | None] = mapped_column(String(50))
    score: Mapped[float | None] = mapped_column(Numeric(4, 2))
    findings: Mapped[dict | None] = mapped_column(JSONB)
    citations: Mapped[dict | None] = mapped_column(JSONB)
    agent_model: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    comparison: Mapped["Comparison"] = relationship(back_populates="analysis_results")
    repository: Mapped["Repository"] = relationship(back_populates="analysis_results")


class ComparisonReport(Base):
    __tablename__ = "comparison_reports"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    comparison_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("comparisons.id"))
    similarity_matrix: Mapped[dict | None] = mapped_column(JSONB)
    unique_features: Mapped[dict | None] = mapped_column(JSONB)
    verdict: Mapped[str | None] = mapped_column(Text)
    dimension_scores: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    comparison: Mapped["Comparison"] = relationship(back_populates="report")


class Dependency(Base):
    __tablename__ = "dependencies"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    repo_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("repositories.id", ondelete="CASCADE"))
    name: Mapped[str | None] = mapped_column(String(200))
    version_pinned: Mapped[str | None] = mapped_column(String(100))
    version_latest: Mapped[str | None] = mapped_column(String(100))
    dep_type: Mapped[str | None] = mapped_column(String(20))
    license: Mapped[str | None] = mapped_column(String(100))
    cve_count: Mapped[int] = mapped_column(Integer, default=0)
    weekly_downloads: Mapped[int | None] = mapped_column(BigInteger)
    is_outdated: Mapped[bool | None] = mapped_column(Boolean)

    repository: Mapped["Repository"] = relationship(back_populates="dependencies")
