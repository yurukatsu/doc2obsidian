import tempfile
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile

from doc2obsidian.api.deps import get_pipeline
from doc2obsidian.api.schema import ConvertResponse

router = APIRouter()


@router.post("/convert", response_model=ConvertResponse)
async def convert_document(
    file: UploadFile, summarize: bool = False
) -> ConvertResponse:
    """Upload a document file and convert it to Obsidian markdown.

    Set ``summarize=true`` to also generate a summary.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required.")

    pipeline = get_pipeline()

    with tempfile.NamedTemporaryFile(
        suffix=Path(file.filename).suffix, delete=True
    ) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp.flush()

        result = await pipeline.arun(Path(tmp.name), summarize=summarize)

    return ConvertResponse(
        markdown=result.markdown,
        summary=result.summary,
        source_filename=file.filename,
        mime_type=result.mime_type,
        metadata=result.metadata,
    )
