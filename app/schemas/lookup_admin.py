from pydantic import BaseModel


class MasterOptionCreateRequest(BaseModel):
    name: str
    sort_order: int = 0
    is_active: bool = True


class MasterOptionUpdateRequest(BaseModel):
    name: str | None = None
    sort_order: int | None = None
    is_active: bool | None = None


class MasterOptionResponse(BaseModel):
    id: int
    name: str
    sort_order: int
    is_active: bool


class ReligionCreateRequest(BaseModel):
    name: str
    sort_order: int = 0
    is_active: bool = True


class ReligionUpdateRequest(BaseModel):
    name: str | None = None
    sort_order: int | None = None
    is_active: bool | None = None


class CommunityCreateRequest(BaseModel):
    religion_id: int
    name: str
    sort_order: int = 0
    is_active: bool = True


class CommunityUpdateRequest(BaseModel):
    religion_id: int | None = None
    name: str | None = None
    sort_order: int | None = None
    is_active: bool | None = None


class CommunityResponse(BaseModel):
    id: int
    religion_id: int
    religion_name: str
    name: str
    sort_order: int
    is_active: bool


class CountryCreateRequest(BaseModel):
    name: str
    is_active: bool = True


class CountryUpdateRequest(BaseModel):
    name: str | None = None
    is_active: bool | None = None


class StateCreateRequest(BaseModel):
    country_id: int
    name: str
    is_active: bool = True


class StateUpdateRequest(BaseModel):
    country_id: int | None = None
    name: str | None = None
    is_active: bool | None = None


class CityCreateRequest(BaseModel):
    state_id: int
    name: str
    is_active: bool = True


class CityUpdateRequest(BaseModel):
    state_id: int | None = None
    name: str | None = None
    is_active: bool | None = None


class CountryResponse(BaseModel):
    id: int
    name: str
    is_active: bool


class StateResponse(BaseModel):
    id: int
    country_id: int
    country_name: str
    name: str
    is_active: bool


class CityResponse(BaseModel):
    id: int
    state_id: int
    state_name: str
    name: str
    is_active: bool
