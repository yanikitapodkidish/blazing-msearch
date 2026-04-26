from datetime import datetime
from enum import Enum
import msgspec
from litestar.datastructures import UploadFile


class TaskStatus(str, Enum):
    CREATED = "created"
    QUEUED = "queued"
    PROCESSING = "processing"
    TRANSCRIBED = "transcribed"
    EMBEDDING = "embedding"
    COMPLETED = "completed"
    CANCELED = "canceled"
    FAILED = "failed"


class User(msgspec.Struct):
    id: int
    username: str
    password: bytes
    access_level: int = 0
    active: bool = True


class UploadTaskForm(msgspec.Struct):
    data: UploadFile
    name: str | None = None
    description: str | None = None
    access_level: int = 0
    is_save_media: bool = False


class Task(msgspec.Struct):
    task_id: str
    name: str | None = None
    description: str | None = None
    status: TaskStatus = TaskStatus.CREATED
    access_level: int = 0

    is_transcribed: bool = False
    is_embedded: bool = False

    is_save_media: bool = False
    is_media_saved: bool = False
    media_path: str | None = None

    created_at: datetime | None = None
    updated_at: datetime | None = None


class Transcription(msgspec.Struct):
    id: int
    task_id: str
    segments: list[dict]
    full_text: str
    created_at: datetime | None = None


class TranscriptionChunk(msgspec.Struct):
    id: int
    task_id: str
    access_level: int
    start_time: str
    end_time: str
    text: str
    embedding: list[float] | None = None


class SearchResult(msgspec.Struct):
    task_id: str
    start_time: str
    end_time: str
    text: str
