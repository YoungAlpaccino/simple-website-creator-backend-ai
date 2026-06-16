import json

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse

from ..ai import provider_status, stream_site_html
from ..deps import get_current_user
from ..models import User
from ..schemas import GenerateRequest

router = APIRouter(prefix="/api/generate", tags=["generate"])


@router.post("")
def generate(
    data: GenerateRequest,
    user: User = Depends(get_current_user),
) -> StreamingResponse:
    """Stream a generated landing page back as Server-Sent Events.

    Each event is `data: {json}\\n\\n` where the JSON is one of:
      {"type": "chunk", "text": "..."}   incremental HTML
      {"type": "done"}                    generation finished
      {"type": "error", "message": "..."} something went wrong
    """
    ready, label = provider_status()
    if not ready:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"AI generation is not configured for provider {label}.",
        )

    def event_stream():
        try:
            for chunk in stream_site_html(data.prompt):
                yield f"data: {json.dumps({'type': 'chunk', 'text': chunk})}\n\n"
            yield f"data: {json.dumps({'type': 'done'})}\n\n"
        except Exception as exc:  # surface a clean message to the client
            yield f"data: {json.dumps({'type': 'error', 'message': str(exc)})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # disable proxy buffering for live streaming
        },
    )
