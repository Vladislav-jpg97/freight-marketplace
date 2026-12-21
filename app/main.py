from fastapi import FastAPI

from app.modules.shipments.router import router as shipments_router
from app.modules.system.router import router as system_router

app = FastAPI(
    title="Freight Marketplace API",
    version="0.1.0",
)

app.include_router(system_router)
app.include_router(shipments_router)
