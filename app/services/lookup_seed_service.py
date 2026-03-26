from sqlalchemy.orm import Session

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


DEFAULT_LOCATIONS = {
    "India": {
        "Maharashtra": ["Mumbai", "Pune", "Nagpur"],
        "Delhi": ["New Delhi", "Dwarka", "Rohini"],
        "Karnataka": ["Bengaluru", "Mysuru", "Mangaluru"],
        "Telangana": ["Hyderabad", "Warangal", "Nizamabad"],
        "Tamil Nadu": ["Chennai", "Coimbatore", "Madurai"],
    },
    "USA": {
        "California": ["Los Angeles", "San Diego", "San Francisco"],
        "New York": ["New York City", "Buffalo", "Rochester"],
        "Texas": ["Houston", "Dallas", "Austin"],
    },
    "Canada": {
        "Ontario": ["Toronto", "Ottawa", "Mississauga"],
        "British Columbia": ["Vancouver", "Surrey", "Victoria"],
    },
}

HEIGHTS = ["4'0\"", "4'1\"", "4'2\"", "4'3\"", "4'4\"", "4'5\"", "4'6\"", "4'7\"", "4'8\"", "4'9\"", "4'10\"", "4'11\"", "5'0\"", "5'1\"", "5'2\"", "5'3\"", "5'4\"", "5'5\"", "5'6\"", "5'7\"", "5'8\"", "5'9\"", "5'10\"", "5'11\"", "6'0\"", "6'1\"", "6'2\"", "6'3\"", "6'4\"", "6'5\"", "6'6\""]
MOTHER_TONGUES = ["Hindi", "English", "Marathi", "Gujarati", "Punjabi", "Bengali", "Tamil", "Telugu", "Kannada", "Malayalam", "Urdu", "Odia", "Assamese", "Nepali", "Sindhi", "Konkani", "Sanskrit", "Maithili", "Bhojpuri", "Rajasthani", "Haryanvi", "Dogri", "Kashmiri", "Manipuri", "Mizo", "Khasi", "Garo", "Bodo", "Santhali", "Tulu", "Kodava", "Chhattisgarhi", "Magahi", "Awadhi", "Bundeli", "Bagheli", "Ladakhi", "Pahari", "Marwari", "Garhwali", "Kumaoni", "Dakhini", "Angika", "Ho", "Mundari", "Kurukh", "Seraiki", "Balti", "Bhili", "Lambani", "French", "German", "Spanish", "Arabic", "Persian", "Turkish", "Russian", "Portuguese", "Other"]
RELIGIONS = ["Hindu", "Muslim", "Sikh", "Christian", "Jain", "Buddhist", "Parsi", "Jewish", "Other"]
COMMUNITIES_BY_RELIGION = {
    "Hindu": ["Brahmin", "Kshatriya", "Vaishya", "Shudra", "Agarwal", "Kayastha", "Rajput", "Yadav", "Jat", "Maratha", "Other"],
    "Muslim": ["Sunni", "Shia", "Syed", "Pathan", "Mughal", "Ansari", "Other"],
    "Sikh": ["Jat Sikh", "Khatri", "Arora", "Ramgarhia", "Other"],
    "Christian": ["Catholic", "Protestant", "Orthodox", "Pentecostal", "Other"],
    "Jain": ["Digambar", "Shwetambar", "Other"],
    "Buddhist": ["Theravada", "Mahayana", "Vajrayana", "Other"],
    "Parsi": ["Parsi", "Irani", "Other"],
    "Jewish": ["Ashkenazi", "Sephardi", "Mizrahi", "Other"],
    "Other": ["Other"],
}
EDUCATION_LEVELS = ["High School", "Diploma", "Graduate", "Post Graduate (PG)", "Doctorate / PhD", "Other"]
ANNUAL_INCOMES = ["No Income", "Below 2 LPA", "2 - 4 LPA", "4 - 6 LPA", "6 - 8 LPA", "8 - 10 LPA", "10 - 15 LPA", "15 - 20 LPA", "20 - 30 LPA", "30 - 50 LPA", "50 LPA and above"]
OCCUPATIONS = ["Software Engineer", "Doctor", "Teacher", "Chartered Accountant", "Business Owner", "Government Employee", "Lawyer", "Nurse", "Designer", "Architect", "Marketing Professional", "Sales Professional", "Banking Professional", "Consultant", "Student", "Homemaker", "Other"]
FAMILY_OCCUPATIONS = ["Software Engineer", "Doctor", "Teacher", "Chartered Accountant", "Business Owner", "Government Employee", "Lawyer", "Nurse", "Designer", "Architect", "Marketing Professional", "Sales Professional", "Banking Professional", "Consultant", "Student", "Homemaker", "Retired", "Farmer", "Self Employed", "Other"]
MANGLIK_STATUSES = ["Yes", "No", "Not Sure"]
MANGLIK_TYPES = ["Anshik Manglik", "Madhyam Manglik", "Purna Manglik"]


def _seed_master_values(db: Session, model, values: list[str]) -> None:
    for index, name in enumerate(values):
        row = db.query(model).filter(model.name == name).first()
        if row is None:
            db.add(model(name=name, sort_order=index, is_active=True))


def seed_default_lookups(db: Session) -> None:
    # Locations
    for country_name, states in DEFAULT_LOCATIONS.items():
        country = db.query(Country).filter(Country.name == country_name).first()
        if country is None:
            country = Country(name=country_name, is_active=True)
            db.add(country)
            db.flush()

        for state_name, cities in states.items():
            state = (
                db.query(State)
                .filter(State.country_id == country.id, State.name == state_name)
                .first()
            )
            if state is None:
                state = State(country_id=country.id, name=state_name, is_active=True)
                db.add(state)
                db.flush()

            for city_name in cities:
                city = (
                    db.query(City)
                    .filter(City.state_id == state.id, City.name == city_name)
                    .first()
                )
                if city is None:
                    db.add(City(state_id=state.id, name=city_name, is_active=True))

    # Dedicated master tables
    _seed_master_values(db, HeightMaster, HEIGHTS)
    _seed_master_values(db, MotherTongueMaster, MOTHER_TONGUES)
    _seed_master_values(db, ReligionMaster, RELIGIONS)
    _seed_master_values(db, EducationLevelMaster, EDUCATION_LEVELS)
    _seed_master_values(db, AnnualIncomeMaster, ANNUAL_INCOMES)
    _seed_master_values(db, OccupationMaster, OCCUPATIONS)
    _seed_master_values(db, FamilyOccupationMaster, FAMILY_OCCUPATIONS)
    _seed_master_values(db, ManglikStatusMaster, MANGLIK_STATUSES)
    _seed_master_values(db, ManglikTypeMaster, MANGLIK_TYPES)

    db.flush()

    for religion_name, communities in COMMUNITIES_BY_RELIGION.items():
        religion = db.query(ReligionMaster).filter(ReligionMaster.name == religion_name).first()
        if religion is None:
            continue

        for index, community_name in enumerate(communities):
            row = (
                db.query(CommunityMaster)
                .filter(
                    CommunityMaster.religion_id == religion.id,
                    CommunityMaster.name == community_name,
                )
                .first()
            )
            if row is None:
                db.add(
                    CommunityMaster(
                        religion_id=religion.id,
                        name=community_name,
                        sort_order=index,
                        is_active=True,
                    )
                )

    db.commit()
