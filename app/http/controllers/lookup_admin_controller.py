from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.models.lookup import (
    AnnualIncomeMaster,
    City,
    CommunityMaster,
    Country,
    EducationLevelMaster,
    FamilyOccupationMaster,
    HeightMaster,
    ManglikStatusMaster,
    ManglikTypeMaster,
    MotherTongueMaster,
    OccupationMaster,
    ReligionMaster,
    State,
)
from app.schemas.lookup_admin import (
    CityCreateRequest,
    CityResponse,
    CityUpdateRequest,
    CommunityCreateRequest,
    CommunityResponse,
    CommunityUpdateRequest,
    CountryCreateRequest,
    CountryResponse,
    CountryUpdateRequest,
    MasterOptionCreateRequest,
    MasterOptionResponse,
    MasterOptionUpdateRequest,
    ReligionCreateRequest,
    ReligionUpdateRequest,
    StateCreateRequest,
    StateResponse,
    StateUpdateRequest,
)

router = APIRouter()

MASTER_MODEL_MAP = {
    "height": HeightMaster,
    "mother-tongue": MotherTongueMaster,
    "education-level": EducationLevelMaster,
    "annual-income": AnnualIncomeMaster,
    "occupation": OccupationMaster,
    "family-occupation": FamilyOccupationMaster,
    "manglik-status": ManglikStatusMaster,
    "manglik-type": ManglikTypeMaster,
}


def require_admin(
    x_admin_username: str | None = Header(default=None, alias="X-Admin-Username"),
    x_admin_password: str | None = Header(default=None, alias="X-Admin-Password"),
):
    if x_admin_username != settings.ADMIN_USERNAME or x_admin_password != settings.ADMIN_PASSWORD:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin credentials")


def _get_model(master_type: str):
    model = MASTER_MODEL_MAP.get(master_type)
    if model is None:
        allowed = ", ".join(MASTER_MODEL_MAP.keys())
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid master type. Allowed: {allowed}")
    return model


@router.get("/masters/{master_type}", response_model=list[MasterOptionResponse], dependencies=[Depends(require_admin)])
def list_master_options(master_type: str, include_inactive: bool = Query(default=False), db: Session = Depends(get_db)):
    model = _get_model(master_type)
    q = db.query(model)
    if not include_inactive:
        q = q.filter(model.is_active.is_(True))
    rows = q.order_by(model.sort_order.asc(), model.name.asc()).all()
    return [MasterOptionResponse(id=row.id, name=row.name, sort_order=row.sort_order, is_active=row.is_active) for row in rows]


@router.post("/masters/{master_type}", response_model=MasterOptionResponse, dependencies=[Depends(require_admin)])
def create_master_option(master_type: str, payload: MasterOptionCreateRequest, db: Session = Depends(get_db)):
    model = _get_model(master_type)
    existing = db.query(model).filter(model.name == payload.name.strip()).first()
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Value already exists")

    row = model(name=payload.name.strip(), sort_order=payload.sort_order, is_active=payload.is_active)
    db.add(row)
    db.commit()
    db.refresh(row)
    return MasterOptionResponse(id=row.id, name=row.name, sort_order=row.sort_order, is_active=row.is_active)


@router.put("/masters/{master_type}/{option_id}", response_model=MasterOptionResponse, dependencies=[Depends(require_admin)])
def update_master_option(master_type: str, option_id: int, payload: MasterOptionUpdateRequest, db: Session = Depends(get_db)):
    model = _get_model(master_type)
    row = db.query(model).filter(model.id == option_id).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Option not found")

    data = payload.model_dump(exclude_unset=True)
    if "name" in data and data["name"] is not None:
        row.name = data["name"].strip()
    if "sort_order" in data:
        row.sort_order = data["sort_order"]
    if "is_active" in data:
        row.is_active = data["is_active"]

    db.commit()
    db.refresh(row)
    return MasterOptionResponse(id=row.id, name=row.name, sort_order=row.sort_order, is_active=row.is_active)


@router.delete("/masters/{master_type}/{option_id}", dependencies=[Depends(require_admin)])
def delete_master_option(master_type: str, option_id: int, db: Session = Depends(get_db)):
    model = _get_model(master_type)
    row = db.query(model).filter(model.id == option_id).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Option not found")

    db.delete(row)
    db.commit()
    return {"success": True}


@router.get("/religions", response_model=list[MasterOptionResponse], dependencies=[Depends(require_admin)])
def list_religions(include_inactive: bool = Query(default=False), db: Session = Depends(get_db)):
    q = db.query(ReligionMaster)
    if not include_inactive:
        q = q.filter(ReligionMaster.is_active.is_(True))
    rows = q.order_by(ReligionMaster.sort_order.asc(), ReligionMaster.name.asc()).all()
    return [MasterOptionResponse(id=row.id, name=row.name, sort_order=row.sort_order, is_active=row.is_active) for row in rows]


@router.post("/religions", response_model=MasterOptionResponse, dependencies=[Depends(require_admin)])
def create_religion(payload: ReligionCreateRequest, db: Session = Depends(get_db)):
    existing = db.query(ReligionMaster).filter(ReligionMaster.name == payload.name.strip()).first()
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Religion already exists")

    row = ReligionMaster(name=payload.name.strip(), sort_order=payload.sort_order, is_active=payload.is_active)
    db.add(row)
    db.commit()
    db.refresh(row)
    return MasterOptionResponse(id=row.id, name=row.name, sort_order=row.sort_order, is_active=row.is_active)


@router.put("/religions/{religion_id}", response_model=MasterOptionResponse, dependencies=[Depends(require_admin)])
def update_religion(religion_id: int, payload: ReligionUpdateRequest, db: Session = Depends(get_db)):
    row = db.query(ReligionMaster).filter(ReligionMaster.id == religion_id).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Religion not found")

    data = payload.model_dump(exclude_unset=True)
    if "name" in data and data["name"] is not None:
        row.name = data["name"].strip()
    if "sort_order" in data:
        row.sort_order = data["sort_order"]
    if "is_active" in data:
        row.is_active = data["is_active"]

    db.commit()
    db.refresh(row)
    return MasterOptionResponse(id=row.id, name=row.name, sort_order=row.sort_order, is_active=row.is_active)


@router.delete("/religions/{religion_id}", dependencies=[Depends(require_admin)])
def delete_religion(religion_id: int, db: Session = Depends(get_db)):
    row = db.query(ReligionMaster).filter(ReligionMaster.id == religion_id).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Religion not found")
    db.delete(row)
    db.commit()
    return {"success": True}


@router.get("/communities", response_model=list[CommunityResponse], dependencies=[Depends(require_admin)])
def list_communities(religion_id: int | None = Query(default=None), include_inactive: bool = Query(default=False), db: Session = Depends(get_db)):
    q = db.query(CommunityMaster).join(ReligionMaster, CommunityMaster.religion_id == ReligionMaster.id)
    if religion_id is not None:
        q = q.filter(CommunityMaster.religion_id == religion_id)
    if not include_inactive:
        q = q.filter(CommunityMaster.is_active.is_(True))

    rows = q.order_by(CommunityMaster.religion_id.asc(), CommunityMaster.sort_order.asc(), CommunityMaster.name.asc()).all()
    return [
        CommunityResponse(
            id=row.id,
            religion_id=row.religion_id,
            religion_name=row.religion.name,
            name=row.name,
            sort_order=row.sort_order,
            is_active=row.is_active,
        )
        for row in rows
    ]


@router.post("/communities", response_model=CommunityResponse, dependencies=[Depends(require_admin)])
def create_community(payload: CommunityCreateRequest, db: Session = Depends(get_db)):
    religion = db.query(ReligionMaster).filter(ReligionMaster.id == payload.religion_id).first()
    if religion is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Religion not found")

    existing = (
        db.query(CommunityMaster)
        .filter(CommunityMaster.religion_id == payload.religion_id, CommunityMaster.name == payload.name.strip())
        .first()
    )
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Community already exists for this religion")

    row = CommunityMaster(
        religion_id=payload.religion_id,
        name=payload.name.strip(),
        sort_order=payload.sort_order,
        is_active=payload.is_active,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return CommunityResponse(
        id=row.id,
        religion_id=row.religion_id,
        religion_name=religion.name,
        name=row.name,
        sort_order=row.sort_order,
        is_active=row.is_active,
    )


@router.put("/communities/{community_id}", response_model=CommunityResponse, dependencies=[Depends(require_admin)])
def update_community(community_id: int, payload: CommunityUpdateRequest, db: Session = Depends(get_db)):
    row = db.query(CommunityMaster).filter(CommunityMaster.id == community_id).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Community not found")

    data = payload.model_dump(exclude_unset=True)
    if "religion_id" in data and data["religion_id"] is not None:
        religion = db.query(ReligionMaster).filter(ReligionMaster.id == data["religion_id"]).first()
        if religion is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Religion not found")
        row.religion_id = data["religion_id"]

    if "name" in data and data["name"] is not None:
        row.name = data["name"].strip()
    if "sort_order" in data:
        row.sort_order = data["sort_order"]
    if "is_active" in data:
        row.is_active = data["is_active"]

    db.commit()
    db.refresh(row)
    return CommunityResponse(
        id=row.id,
        religion_id=row.religion_id,
        religion_name=row.religion.name,
        name=row.name,
        sort_order=row.sort_order,
        is_active=row.is_active,
    )


@router.delete("/communities/{community_id}", dependencies=[Depends(require_admin)])
def delete_community(community_id: int, db: Session = Depends(get_db)):
    row = db.query(CommunityMaster).filter(CommunityMaster.id == community_id).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Community not found")

    db.delete(row)
    db.commit()
    return {"success": True}


@router.get("/countries", response_model=list[CountryResponse], dependencies=[Depends(require_admin)])
def list_countries(include_inactive: bool = Query(default=False), db: Session = Depends(get_db)):
    q = db.query(Country)
    if not include_inactive:
        q = q.filter(Country.is_active.is_(True))
    rows = q.order_by(Country.name.asc()).all()
    return [CountryResponse(id=row.id, name=row.name, is_active=row.is_active) for row in rows]


@router.post("/countries", response_model=CountryResponse, dependencies=[Depends(require_admin)])
def create_country(payload: CountryCreateRequest, db: Session = Depends(get_db)):
    existing = db.query(Country).filter(Country.name == payload.name.strip()).first()
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Country already exists")
    row = Country(name=payload.name.strip(), is_active=payload.is_active)
    db.add(row)
    db.commit()
    db.refresh(row)
    return CountryResponse(id=row.id, name=row.name, is_active=row.is_active)


@router.put("/countries/{country_id}", response_model=CountryResponse, dependencies=[Depends(require_admin)])
def update_country(country_id: int, payload: CountryUpdateRequest, db: Session = Depends(get_db)):
    row = db.query(Country).filter(Country.id == country_id).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Country not found")

    data = payload.model_dump(exclude_unset=True)
    if "name" in data and data["name"] is not None:
        row.name = data["name"].strip()
    if "is_active" in data:
        row.is_active = data["is_active"]

    db.commit()
    db.refresh(row)
    return CountryResponse(id=row.id, name=row.name, is_active=row.is_active)


@router.delete("/countries/{country_id}", dependencies=[Depends(require_admin)])
def delete_country(country_id: int, db: Session = Depends(get_db)):
    row = db.query(Country).filter(Country.id == country_id).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Country not found")

    db.delete(row)
    db.commit()
    return {"success": True}


@router.get("/states", response_model=list[StateResponse], dependencies=[Depends(require_admin)])
def list_states(country_id: int | None = Query(default=None), include_inactive: bool = Query(default=False), db: Session = Depends(get_db)):
    q = db.query(State).join(Country, State.country_id == Country.id)
    if country_id is not None:
        q = q.filter(State.country_id == country_id)
    if not include_inactive:
        q = q.filter(State.is_active.is_(True))
    rows = q.order_by(State.country_id.asc(), State.name.asc()).all()
    return [
        StateResponse(
            id=row.id,
            country_id=row.country_id,
            country_name=row.country.name,
            name=row.name,
            is_active=row.is_active,
        )
        for row in rows
    ]


@router.post("/states", response_model=StateResponse, dependencies=[Depends(require_admin)])
def create_state(payload: StateCreateRequest, db: Session = Depends(get_db)):
    country = db.query(Country).filter(Country.id == payload.country_id).first()
    if country is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Country not found")

    existing = db.query(State).filter(State.country_id == payload.country_id, State.name == payload.name.strip()).first()
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="State already exists for this country")

    row = State(country_id=payload.country_id, name=payload.name.strip(), is_active=payload.is_active)
    db.add(row)
    db.commit()
    db.refresh(row)
    return StateResponse(id=row.id, country_id=row.country_id, country_name=country.name, name=row.name, is_active=row.is_active)


@router.put("/states/{state_id}", response_model=StateResponse, dependencies=[Depends(require_admin)])
def update_state(state_id: int, payload: StateUpdateRequest, db: Session = Depends(get_db)):
    row = db.query(State).filter(State.id == state_id).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="State not found")

    data = payload.model_dump(exclude_unset=True)
    if "country_id" in data and data["country_id"] is not None:
        country = db.query(Country).filter(Country.id == data["country_id"]).first()
        if country is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Country not found")
        row.country_id = data["country_id"]

    if "name" in data and data["name"] is not None:
        row.name = data["name"].strip()
    if "is_active" in data:
        row.is_active = data["is_active"]

    db.commit()
    db.refresh(row)
    return StateResponse(id=row.id, country_id=row.country_id, country_name=row.country.name, name=row.name, is_active=row.is_active)


@router.delete("/states/{state_id}", dependencies=[Depends(require_admin)])
def delete_state(state_id: int, db: Session = Depends(get_db)):
    row = db.query(State).filter(State.id == state_id).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="State not found")

    db.delete(row)
    db.commit()
    return {"success": True}


@router.get("/cities", response_model=list[CityResponse], dependencies=[Depends(require_admin)])
def list_cities(state_id: int | None = Query(default=None), include_inactive: bool = Query(default=False), db: Session = Depends(get_db)):
    q = db.query(City).join(State, City.state_id == State.id)
    if state_id is not None:
        q = q.filter(City.state_id == state_id)
    if not include_inactive:
        q = q.filter(City.is_active.is_(True))

    rows = q.order_by(City.state_id.asc(), City.name.asc()).all()
    return [CityResponse(id=row.id, state_id=row.state_id, state_name=row.state.name, name=row.name, is_active=row.is_active) for row in rows]


@router.post("/cities", response_model=CityResponse, dependencies=[Depends(require_admin)])
def create_city(payload: CityCreateRequest, db: Session = Depends(get_db)):
    state_row = db.query(State).filter(State.id == payload.state_id).first()
    if state_row is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="State not found")

    existing = db.query(City).filter(City.state_id == payload.state_id, City.name == payload.name.strip()).first()
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="City already exists for this state")

    row = City(state_id=payload.state_id, name=payload.name.strip(), is_active=payload.is_active)
    db.add(row)
    db.commit()
    db.refresh(row)
    return CityResponse(id=row.id, state_id=row.state_id, state_name=state_row.name, name=row.name, is_active=row.is_active)


@router.put("/cities/{city_id}", response_model=CityResponse, dependencies=[Depends(require_admin)])
def update_city(city_id: int, payload: CityUpdateRequest, db: Session = Depends(get_db)):
    row = db.query(City).filter(City.id == city_id).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="City not found")

    data = payload.model_dump(exclude_unset=True)
    if "state_id" in data and data["state_id"] is not None:
        state_row = db.query(State).filter(State.id == data["state_id"]).first()
        if state_row is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="State not found")
        row.state_id = data["state_id"]

    if "name" in data and data["name"] is not None:
        row.name = data["name"].strip()
    if "is_active" in data:
        row.is_active = data["is_active"]

    db.commit()
    db.refresh(row)
    return CityResponse(id=row.id, state_id=row.state_id, state_name=row.state.name, name=row.name, is_active=row.is_active)


@router.delete("/cities/{city_id}", dependencies=[Depends(require_admin)])
def delete_city(city_id: int, db: Session = Depends(get_db)):
    row = db.query(City).filter(City.id == city_id).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="City not found")

    db.delete(row)
    db.commit()
    return {"success": True}
