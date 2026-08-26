from fastapi import APIRouter

from app.api.v1.ai_settings import router as ai_settings_router
from app.modules.material_library.router import router as material_library_router
from app.modules.topic_decision.router import router as topic_decision_router

v1_router = APIRouter(prefix="/v1")
v1_router.include_router(ai_settings_router)
v1_router.include_router(topic_decision_router)
v1_router.include_router(material_library_router)
