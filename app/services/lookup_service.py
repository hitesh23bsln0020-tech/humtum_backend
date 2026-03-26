from collections import defaultdict

from sqlalchemy.orm import Session, selectinload

from app.models.lookup import (
    AnnualIncomeMaster,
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
from app.schemas.lookup import CityLookup, CountryLookup, ProfileFormLookupsResponse, StateLookup


class LookupService:
    @staticmethod
    def _active_values(db: Session, model) -> list[str]:
        rows = (
            db.query(model)
            .filter(model.is_active.is_(True))
            .order_by(model.sort_order.asc(), model.name.asc())
            .all()
        )
        return [row.name for row in rows]

    @staticmethod
    def get_profile_form_lookups(db: Session) -> ProfileFormLookupsResponse:
        countries = (
            db.query(Country)
            .options(selectinload(Country.states).selectinload(State.cities))
            .filter(Country.is_active.is_(True))
            .order_by(Country.name.asc())
            .all()
        )

        country_items = []
        for country in countries:
            states = sorted([s for s in country.states if s.is_active], key=lambda x: x.name.lower())
            state_items = []
            for state in states:
                cities = sorted([c for c in state.cities if c.is_active], key=lambda x: x.name.lower())
                state_items.append(
                    StateLookup(
                        id=state.id,
                        name=state.name,
                        cities=[CityLookup(id=city.id, name=city.name) for city in cities],
                    )
                )

            country_items.append(CountryLookup(id=country.id, name=country.name, states=state_items))

        options_by_category: dict[str, list[str]] = defaultdict(list)

        options_by_category["height"] = LookupService._active_values(db, HeightMaster)
        options_by_category["mother_tongue"] = LookupService._active_values(db, MotherTongueMaster)
        options_by_category["education_level"] = LookupService._active_values(db, EducationLevelMaster)
        options_by_category["annual_income"] = LookupService._active_values(db, AnnualIncomeMaster)
        options_by_category["occupation"] = LookupService._active_values(db, OccupationMaster)
        options_by_category["family_occupation"] = LookupService._active_values(db, FamilyOccupationMaster)
        options_by_category["manglik"] = LookupService._active_values(db, ManglikStatusMaster)
        options_by_category["manglik_type"] = LookupService._active_values(db, ManglikTypeMaster)

        religions = (
            db.query(ReligionMaster)
            .options(selectinload(ReligionMaster.communities))
            .filter(ReligionMaster.is_active.is_(True))
            .order_by(ReligionMaster.sort_order.asc(), ReligionMaster.name.asc())
            .all()
        )
        options_by_category["religion"] = [r.name for r in religions]

        for religion in religions:
            key = f"community:{religion.name.lower()}"
            communities = sorted(
                [c for c in religion.communities if c.is_active],
                key=lambda x: (x.sort_order, x.name.lower()),
            )
            options_by_category[key] = [c.name for c in communities]

        return ProfileFormLookupsResponse(countries=country_items, options=dict(options_by_category))
