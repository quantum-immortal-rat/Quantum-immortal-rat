import time
from uuid import uuid4
from sqlalchemy import Boolean, Float, ForeignKey, Index, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from backend.db import Base


def uid(): return str(uuid4())


class Video(Base):
    __tablename__ = 'videos'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(200))
    path: Mapped[str] = mapped_column(Text)
    sha256: Mapped[str] = mapped_column(String(64))
    fps: Mapped[float] = mapped_column(Float)
    duration: Mapped[float] = mapped_column(Float)
    width: Mapped[int] = mapped_column(Integer)
    height: Mapped[int] = mapped_column(Integer)
    source: Mapped[str] = mapped_column(Text, default='authorized upload')
    license: Mapped[str] = mapped_column(Text)
    authorized: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[float] = mapped_column(Float, default=time.time)


class Pose(Base):
    __tablename__ = 'poses'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    video_id: Mapped[str] = mapped_column(ForeignKey('videos.id'), index=True)
    path: Mapped[str] = mapped_column(Text)
    sha256: Mapped[str] = mapped_column(String(64))
    frames: Mapped[int] = mapped_column(Integer)
    provenance: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[float] = mapped_column(Float, default=time.time)


class Annotation(Base):
    __tablename__ = 'annotations'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    video_id: Mapped[str] = mapped_column(ForeignKey('videos.id'), index=True)
    start: Mapped[float] = mapped_column(Float)
    end: Mapped[float] = mapped_column(Float)
    state: Mapped[str] = mapped_column(String(30))
    reviewed: Mapped[bool] = mapped_column(Boolean, default=False)


class LearnedModel(Base):
    __tablename__ = 'behavior_models'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(200))
    path: Mapped[str] = mapped_column(Text)
    sha256: Mapped[str] = mapped_column(String(64))
    manifest: Mapped[dict] = mapped_column(JSON)
    metrics: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[float] = mapped_column(Float, default=time.time)


class Specimen(Base):
    __tablename__ = 'specimens'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(160))
    parent_id: Mapped[str | None] = mapped_column(ForeignKey('specimens.id'), nullable=True)
    model_id: Mapped[str | None] = mapped_column(ForeignKey('behavior_models.id'), nullable=True)
    video_id: Mapped[str | None] = mapped_column(ForeignKey('videos.id'), nullable=True)
    mode: Mapped[str] = mapped_column(String(20), default='mirror')
    state: Mapped[dict] = mapped_column(JSON, default=dict)
    pause_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    independence_at: Mapped[float | None] = mapped_column(Float, nullable=True)
    sequence: Mapped[int] = mapped_column(Integer, default=0)
    head_hash: Mapped[str] = mapped_column(String(64), default='0'*64)
    created_at: Mapped[float] = mapped_column(Float, default=time.time)


class QuantumJob(Base):
    __tablename__ = 'quantum_jobs'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    remote_id: Mapped[str | None] = mapped_column(String(120), unique=True, nullable=True)
    backend: Mapped[str | None] = mapped_column(String(160), nullable=True)
    kind: Mapped[str] = mapped_column(String(20))
    qubits: Mapped[int] = mapped_column(Integer)
    shots: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(40), default='requested')
    source: Mapped[str] = mapped_column(String(40), default='ibm-hardware')
    raw_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    result_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    claimed_at: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[float] = mapped_column(Float, default=time.time)


class QuantumBit(Base):
    __tablename__ = 'quantum_bits'
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[str] = mapped_column(ForeignKey('quantum_jobs.id'), index=True)
    offset: Mapped[int] = mapped_column(Integer)
    value: Mapped[int] = mapped_column(Integer)
    provenance: Mapped[dict] = mapped_column(JSON)
    specimen_id: Mapped[str | None] = mapped_column(ForeignKey('specimens.id'), nullable=True)
    decision_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    __table_args__ = (UniqueConstraint('job_id', 'offset'), Index('ix_bits_available', 'decision_id', 'id'))


class Event(Base):
    __tablename__ = 'events'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    specimen_id: Mapped[str] = mapped_column(ForeignKey('specimens.id'), index=True)
    sequence: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String(40))
    payload: Mapped[dict] = mapped_column(JSON)
    previous_hash: Mapped[str] = mapped_column(String(64))
    hash: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[float] = mapped_column(Float, default=time.time)
    __table_args__ = (UniqueConstraint('specimen_id', 'sequence'),)


class Task(Base):
    __tablename__ = 'tasks'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    kind: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(30), default='queued')
    parameters: Mapped[dict] = mapped_column(JSON)
    result: Mapped[dict] = mapped_column(JSON, default=dict)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[float] = mapped_column(Float, default=time.time)
