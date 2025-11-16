"""Middleware for FastAPI application."""

import time
import uuid
import logging
from typing import Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware


logger = logging.getLogger(__name__)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware for logging HTTP requests and responses."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process and log each request.

        Args:
            request: Incoming HTTP request
            call_next: Next middleware or endpoint handler

        Returns:
            HTTP response
        """
        # Generate request ID
        request_id = f"req_{uuid.uuid4().hex[:8]}"
        request.state.request_id = request_id

        # Start timing
        start_time = time.time()

        # Log request
        logger.info(
            f"[{request_id}] {request.method} {request.url.path} "
            f"from {request.client.host if request.client else 'unknown'}"
        )

        try:
            # Process request
            response = await call_next(request)

            # Calculate duration
            duration = time.time() - start_time

            # Add request ID to response headers
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Response-Time"] = f"{duration:.3f}s"

            # Log response
            logger.info(
                f"[{request_id}] {request.method} {request.url.path} "
                f"completed with {response.status_code} in {duration:.3f}s"
            )

            return response

        except Exception as e:
            # Calculate duration
            duration = time.time() - start_time

            # Log error
            logger.error(
                f"[{request_id}] {request.method} {request.url.path} "
                f"failed after {duration:.3f}s: {str(e)}"
            )

            # Return error response
            return JSONResponse(
                status_code=500,
                content={
                    "error": "INTERNAL_SERVER_ERROR",
                    "message": "An internal error occurred",
                    "request_id": request_id,
                    "timestamp": time.time()
                },
                headers={
                    "X-Request-ID": request_id,
                    "X-Response-Time": f"{duration:.3f}s"
                }
            )


class ErrorHandlingMiddleware(BaseHTTPMiddleware):
    """Middleware for handling uncaught exceptions."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Handle exceptions and format error responses.

        Args:
            request: Incoming HTTP request
            call_next: Next middleware or endpoint handler

        Returns:
            HTTP response
        """
        try:
            response = await call_next(request)
            return response

        except ValueError as e:
            # Handle validation errors
            logger.error(f"Validation error: {str(e)}")
            return JSONResponse(
                status_code=400,
                content={
                    "error": "VALIDATION_ERROR",
                    "message": str(e),
                    "request_id": getattr(request.state, "request_id", None)
                }
            )

        except FileNotFoundError as e:
            # Handle file not found errors
            logger.error(f"File not found: {str(e)}")
            return JSONResponse(
                status_code=404,
                content={
                    "error": "FILE_NOT_FOUND",
                    "message": str(e),
                    "request_id": getattr(request.state, "request_id", None)
                }
            )

        except PermissionError as e:
            # Handle permission errors
            logger.error(f"Permission denied: {str(e)}")
            return JSONResponse(
                status_code=403,
                content={
                    "error": "PERMISSION_DENIED",
                    "message": str(e),
                    "request_id": getattr(request.state, "request_id", None)
                }
            )

        except Exception as e:
            # Handle all other exceptions
            logger.exception(f"Unhandled exception: {str(e)}")
            return JSONResponse(
                status_code=500,
                content={
                    "error": "INTERNAL_SERVER_ERROR",
                    "message": "An unexpected error occurred",
                    "details": str(e) if logger.level <= logging.DEBUG else None,
                    "request_id": getattr(request.state, "request_id", None)
                }
            )


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple rate limiting middleware."""

    def __init__(self, app, max_requests: int = 100, window_seconds: int = 60):
        """Initialize rate limiter.

        Args:
            app: FastAPI application
            max_requests: Maximum requests per window
            window_seconds: Time window in seconds
        """
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.request_counts = {}

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Apply rate limiting.

        Args:
            request: Incoming HTTP request
            call_next: Next middleware or endpoint handler

        Returns:
            HTTP response
        """
        # Get client IP
        client_ip = request.client.host if request.client else "unknown"

        # Skip rate limiting for health checks
        if request.url.path in ["/health", "/ready", "/liveness"]:
            return await call_next(request)

        # Get current time window
        current_window = int(time.time() / self.window_seconds)

        # Initialize or update request count
        if client_ip not in self.request_counts:
            self.request_counts[client_ip] = {}

        if current_window not in self.request_counts[client_ip]:
            # Clean old windows
            self.request_counts[client_ip] = {current_window: 0}

        # Check rate limit
        if self.request_counts[client_ip][current_window] >= self.max_requests:
            logger.warning(f"Rate limit exceeded for {client_ip}")
            return JSONResponse(
                status_code=429,
                content={
                    "error": "RATE_LIMIT_EXCEEDED",
                    "message": f"Too many requests. Maximum {self.max_requests} requests per {self.window_seconds} seconds.",
                    "retry_after": self.window_seconds
                },
                headers={
                    "Retry-After": str(self.window_seconds),
                    "X-RateLimit-Limit": str(self.max_requests),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str((current_window + 1) * self.window_seconds)
                }
            )

        # Increment request count
        self.request_counts[client_ip][current_window] += 1
        remaining = self.max_requests - self.request_counts[client_ip][current_window]

        # Process request
        response = await call_next(request)

        # Add rate limit headers
        response.headers["X-RateLimit-Limit"] = str(self.max_requests)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str((current_window + 1) * self.window_seconds)

        return response