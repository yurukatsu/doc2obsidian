from enum import StrEnum

from pydantic import BaseModel, Field


class ConvertResponse(BaseModel):
    """Response schema for document conversion (direct result)."""

    markdown: str
    source_filename: str
    mime_type: str = ""
    metadata: dict = Field(default_factory=dict)


class JobEnqueuedResponse(BaseModel):
    """Returned when a conversion job is accepted."""

    job_id: str
    status: str = "queued"


class JobStatus(StrEnum):
    queued = "queued"
    in_progress = "in_progress"
    complete = "complete"
    not_found = "not_found"
    failed = "failed"


class JobStatusResponse(BaseModel):
    """Status of a conversion job."""

    job_id: str
    status: JobStatus
    result: ConvertResponse | None = None
    error: str | None = None
