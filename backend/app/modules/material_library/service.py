from app.modules.material_library.schemas import ModuleOverview


def get_overview() -> ModuleOverview:
    return ModuleOverview(module="material-library", status="ready")
