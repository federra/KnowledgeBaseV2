from fastapi import APIRouter

from app.modules.material_library.schemas import ModuleOverview
from app.modules.material_library.service import get_overview

router = APIRouter(prefix="/materials", tags=["material-library"])


@router.get("/overview", response_model=ModuleOverview)
def overview() -> ModuleOverview:
    return get_overview()
