import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from src.core.config import HOST, PORT, ALLOWED_ORIGINS
from src.core.rate_limit import limiter
from src.core.exceptions import DatabaseConnectionError
from src.api.router import api_router
from src.services.database import DatabaseService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle startup and shutdown events."""
    # Startup
    logger.info("Connecting to database on startup...")
    DatabaseService.connect()
    yield
    # Shutdown (cleanup if needed)
    logger.info("Application shutting down.")


app = FastAPI(title="Personal Assistant Backend", lifespan=lifespan)

# Register SlowAPI
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Global Exception Handler for Database
@app.exception_handler(DatabaseConnectionError)
async def database_exception_handler(request: Request, exc: DatabaseConnectionError):
    logger.error(f"Global Exception caught: {exc.message}")
    return JSONResponse(
        status_code=500,
        content={"message": "Internal Server Error", "details": exc.message},
    )

# CORS middleware — specific methods/headers only (no wildcards for production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-API-Key", "Accept", "Cache-Control"],
)

# Remove the old deprecated on_event startup handler (replaced by lifespan above)

# Mount frontend static directory (Vite build output)
try:
    app.mount("/static", StaticFiles(directory="../frontend/dist"), name="static")
except RuntimeError:
    logger.warning("Frontend dist directory not found. Run 'npm run build' in /frontend first.")


@app.get("/")
async def read_index():
    """Serves the front page index.html from Vite build output."""
    return FileResponse("../frontend/dist/index.html")

# Include all API routes
app.include_router(api_router, prefix="/api")


if __name__ == "__main__":
    import uvicorn

    logger.info(f"Starting server on {HOST}:{PORT}...")
    uvicorn.run("src.main:app", host=HOST, port=PORT, reload=True)
