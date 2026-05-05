"""Mecenas API - Plataforma de Financiamento Coletivo Cultural"""
from fastapi import FastAPI, APIRouter
from starlette.middleware.cors import CORSMiddleware
import logging

from database import db, client
from routes import auth, works, campaigns, users, social
from routes import galleries, subgoals, campaign_updates
from routes import sponsorships, profiles, referrals

# Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# FastAPI app
app = FastAPI(
    title="Mecenas API",
    version="2.0.0",
    description="Mecenas - Plataforma de Financiamento Coletivo Cultural",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Main API router
api_router = APIRouter(prefix="/api", tags=["API"])

# Include all route modules
api_router.include_router(auth.router, tags=["Autenticacao"])
api_router.include_router(works.router, tags=["Obras"])
api_router.include_router(campaigns.router, tags=["Campanhas"])
api_router.include_router(users.router, tags=["Usuarios"])
api_router.include_router(social.router, tags=["Social"])
api_router.include_router(galleries.router, tags=["Galerias"])
api_router.include_router(subgoals.router, tags=["Sub-Metas"])
api_router.include_router(campaign_updates.router, tags=["Atualizações da Campanha"])
api_router.include_router(sponsorships.router, tags=["Patronagem"])
api_router.include_router(profiles.router, tags=["Perfil"])
api_router.include_router(referrals.router, tags=["Convites"])

# Include main router in app
app.include_router(api_router)

# Startup/Shutdown events
@app.on_event("startup")
async def startup_db_client():
    logger.info("Connecting to MongoDB...")

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
