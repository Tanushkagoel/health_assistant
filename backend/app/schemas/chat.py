from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None
    phone: str | None = None
    email: str | None = None
    name: str | None = None


class ToolEvent(BaseModel):
    tool: str
    status: str
    input: dict | None = None
    output: dict | str | list | None = None
    message: str | None = None


class AgentEvent(BaseModel):
    agent: str
    action: str


class ChatResponse(BaseModel):
    response: str
    session_id: str
    routed_to: str | None = None
    tool_events: list[ToolEvent] = Field(default_factory=list)
    agent_events: list[AgentEvent] = Field(default_factory=list)
    detected_patient: dict | None = None
    patient_profile: dict | None = None
