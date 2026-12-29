from pydantic import BaseModel, Field, field_validator
from datetime import datetime

class DocumentRoleAssignmentRequest(BaseModel):
    role_name: str = Field(..., min_length=1, max_length=100)

    @field_validator("role_name")
    @classmethod
    def validate_role_name(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Role name cannot be empty or whitespace.")

        return value


class DocumentRoleAssignmentResponse(BaseModel):
    document_id: int
    document_name: str
    role_name: str
    assigned: bool


class DocumentInventoryItem(BaseModel):
    id: int
    name: str
    source: str
    source_id: str | None = None
    source_url: str | None = None
    classification: str
    roles: list[str]


class DocumentInventoryResponse(BaseModel):
    total: int
    documents: list[DocumentInventoryItem]

class DocumentAccessAuditItem(BaseModel):
    id: int
    action: str
    actor_username: str
    document_id: int
    document_name: str
    role_name: str
    created_at: datetime


class DocumentAccessAuditResponse(BaseModel):
    total: int
    limit: int
    offset: int
    events: list[DocumentAccessAuditItem]