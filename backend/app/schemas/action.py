from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ActionPreview(BaseModel):
    action_id: str
    action_type: str
    preview: dict
    status: str


class ActionProposalResponse(ActionPreview):
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
