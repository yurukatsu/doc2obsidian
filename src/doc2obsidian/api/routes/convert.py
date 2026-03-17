import uuid
from pathlib import Path

from arq import ArqRedis
from arq.jobs import Job, JobStatus as ArqJobStatus
from fastapi import APIRouter, Depends, HTTPException, UploadFile

from doc2obsidian.api.deps import get_arq_pool, get_upload_dir
from doc2obsidian.api.schema import (
    ConvertResponse,
    JobEnqueuedResponse,
    JobStatus,
    JobStatusResponse,
)

router = APIRouter()


@router.post("/convert", response_model=JobEnqueuedResponse, status_code=202)
async def convert_document(
    file: UploadFile,
    summarize: bool = False,
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
    arq_pool: ArqRedis = Depends(get_arq_pool),
    upload_dir: Path = Depends(get_upload_dir),
) -> JobEnqueuedResponse:
    """Upload a document and enqueue a conversion job.

    Returns ``202 Accepted`` with a ``job_id`` to poll for results.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required.")

    suffix = Path(file.filename).suffix
    file_id = uuid.uuid4().hex
    dest = upload_dir / f"{file_id}{suffix}"

    content = await file.read()
    dest.write_bytes(content)

    job = await arq_pool.enqueue_job(
        "convert_document",
        str(dest),
        summarize,
        chunk_size,
        chunk_overlap,
        _job_id=file_id,
    )
    return JobEnqueuedResponse(job_id=job.job_id)


@router.get("/jobs/{job_id}", response_model=JobStatusResponse)
async def get_job_status(
    job_id: str,
    arq_pool: ArqRedis = Depends(get_arq_pool),
) -> JobStatusResponse:
    """Poll the status of a conversion job."""
    job = Job(job_id=job_id, redis=arq_pool)
    info = await job.info()

    if info is None:
        return JobStatusResponse(job_id=job_id, status=JobStatus.not_found)

    status = await job.status()

    if status == ArqJobStatus.not_found:
        return JobStatusResponse(job_id=job_id, status=JobStatus.not_found)

    if status == ArqJobStatus.queued:
        return JobStatusResponse(job_id=job_id, status=JobStatus.queued)

    if status == ArqJobStatus.in_progress:
        return JobStatusResponse(job_id=job_id, status=JobStatus.in_progress)

    if status == ArqJobStatus.complete:
        if info.success:
            result_data = info.result
            return JobStatusResponse(
                job_id=job_id,
                status=JobStatus.complete,
                result=ConvertResponse(
                    markdown=result_data["markdown"],
                    source_filename=Path(result_data["source_path"]).name,
                    mime_type=result_data.get("mime_type", ""),
                    metadata=result_data.get("metadata", {}),
                ),
            )
        return JobStatusResponse(
            job_id=job_id,
            status=JobStatus.failed,
            error=str(info.result),
        )

    return JobStatusResponse(job_id=job_id, status=JobStatus.failed)
