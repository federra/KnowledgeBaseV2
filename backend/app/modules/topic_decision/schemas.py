from typing import Literal

from pydantic import BaseModel


class ModuleOverview(BaseModel):
    module: Literal["topic-decision"]
    status: Literal["ready"]
