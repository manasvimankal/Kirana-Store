"""
FastAPI application factory and main entry point.
"""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import engine, Base
from app.middleware.error_handler import register_exception_handlers

# Import all route modules
from app.routes import auth, products, cart, orders, customers, coupons, reorder, reports

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown events.
    
    Args:
        app: FastAPI application instance
    """
    # Startup
    logger.info("Starting Kirana Store Backend API...")
    # Note: DB connection is established on first request
    # Run migrations separately with: alembic upgrade head
    logger.info("Database tables initialized")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Kirana Store Backend API...")
    await engine.dispose()


def create_app() -> FastAPI:
    """
    Create and configure FastAPI application.
    
    Returns:
        Configured FastAPI application
    """
    app = FastAPI(
        title="Kirana Store Backend API",
        description="E-commerce backend for local kirana stores",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan
    )
    
    # Add CORS middleware
    cors_origins = settings.CORS_ORIGINS.split(",")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["*"]
    )
    
    # Register exception handlers
    register_exception_handlers(app)
    
    # Include route routers
    app.include_router(auth.router)
    app.include_router(products.router)
    app.include_router(cart.router)
    app.include_router(orders.router)
    app.include_router(customers.router)
    app.include_router(coupons.router)
    app.include_router(reorder.router)
    app.include_router(reports.router)
    
    # Health check endpoint
    @app.get("/health")
    async def health_check():
        """Health check endpoint."""
        return {
            "status": "healthy",
            "service": "Kirana Store Backend API",
            "version": "1.0.0"
        }
    
    logger.info("FastAPI application configured successfully")
    
    return app


# Create the FastAPI application instance
app = create_app()


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=settings.APP_PORT,
        reload=(settings.APP_ENV == "development"),
        log_level="info"
    )
