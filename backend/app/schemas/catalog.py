from pydantic import BaseModel


class MasterListItem(BaseModel):
    id: int
    name: str


class ServiceListItem(BaseModel):
    id: int
    name: str
    duration_minutes: int
