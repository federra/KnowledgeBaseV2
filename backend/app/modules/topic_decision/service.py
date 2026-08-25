from app.modules.topic_decision.schemas import ModuleOverview


def get_overview() -> ModuleOverview:
    return ModuleOverview(module="topic-decision", status="ready")
