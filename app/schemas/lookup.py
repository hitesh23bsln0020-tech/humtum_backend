from pydantic import BaseModel


class CityLookup(BaseModel):
    id: int
    name: str


class StateLookup(BaseModel):
    id: int
    name: str
    cities: list[CityLookup]


class CountryLookup(BaseModel):
    id: int
    name: str
    states: list[StateLookup]


class ProfileFormLookupsResponse(BaseModel):
    countries: list[CountryLookup]
    options: dict[str, list[str]]
