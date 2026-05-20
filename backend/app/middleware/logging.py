import time
import uuid
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from app.utils.logger import logger


class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = str(uuid.uuid4())[:8]
        start_time = time.time()
        
        logger.info(
            f"[{request_id}] --> {request.method} {request.url.path} "
            f"from {request.client.host if request.client else 'unknown'}"
        )
        
        try:
            response: Response = await call_next(request)
            duration_ms = (time.time() - start_time) * 1000
            
            logger.info(
                f"[{request_id}] <-- {response.status_code} "
                f"{request.method} {request.url.path} [{duration_ms:.2f}ms]"
            )
            
            response.headers["X-Request-ID"] = request_id
            return response
            
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            logger.error(
                f"[{request_id}] <-- ERROR {request.method} {request.url.path} "
                f"[{duration_ms:.2f}ms] | {type(e).__name__}: {str(e)}"
            )
            raise