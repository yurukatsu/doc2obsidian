from pydantic import BaseModel, Field


class ConvertRequest(BaseModel):
    """Request schema for document conversion. Used for non-file metadata."""

    pass


class ConvertResponse(BaseModel):
    """Response schema for document conversion."""

    markdown: str
    summary: str | None = None
    source_filename: str
    mime_type: str = ""
    metadata: dict = Field(default_factory=dict)
