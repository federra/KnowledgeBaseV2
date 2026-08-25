from fastapi import APIRouter

from app.modules.topic_decision.schemas import ModuleOverview
from app.modules.topic_decision.service import get_overview

router = APIRouter(prefix="/topics", tags=["topic-decision"])


@router.get("/overview", response_model=ModuleOverview)
def overview() -> ModuleOverview:
    return get_overview()
