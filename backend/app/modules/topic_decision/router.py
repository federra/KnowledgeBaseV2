from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.integrations.llm import LLMServiceError
from app.modules.topic_decision.analysis_service import AnalysisBatchError, CandidateBatchError
from app.modules.topic_decision.data_source import SourceDataError
from app.modules.topic_decision.schemas import ModuleOverview, TopicWorkspace
from app.modules.topic_decision.service import (
    AIConfigMissingError,
    TopicDecisionService,
    default_topic_decision_service,
    get_overview,
)

router = APIRouter(prefix="/topics", tags=["topic-decision"])


@router.get("/overview", response_model=ModuleOverview)
def overview() -> ModuleOverview:
    return get_overview()


def get_topic_decision_service() -> TopicDecisionService:
    return default_topic_decision_service


@router.get("/workspace", response_model=TopicWorkspace)
def workspace(
    service: Annotated[TopicDecisionService, Depends(get_topic_decision_service)],
) -> TopicWorkspace:
    try:
        return service.get_workspace()
    except SourceDataError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": "invalid_source_data", "message": str(error)},
        ) from error


@router.post("/rebuild", response_model=TopicWorkspace)
async def rebuild(
    service: Annotated[TopicDecisionService, Depends(get_topic_decision_service)],
) -> TopicWorkspace:
    try:
        return await service.rebuild_workspace()
    except AIConfigMissingError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "ai_not_configured", "message": str(error)},
        ) from error
    except SourceDataError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": "invalid_source_data", "message": str(error)},
        ) from error
    except LLMServiceError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={
                "code": "ai_service_failed",
                "message": str(error),
                "previous_workspace_available": service.cache_path.exists(),
            },
        ) from error
    except (AnalysisBatchError, CandidateBatchError) as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={
                "code": "ai_service_failed",
                "message": "模型返回的结构化结果不符合契约，请重新分析",
                "previous_workspace_available": service.cache_path.exists(),
            },
        ) from error
