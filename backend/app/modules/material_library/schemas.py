from typing import Literal

from pydantic import BaseModel


class ModuleOverview(BaseModel):
    module: Literal["material-library"]
    status: Literal["ready"]
