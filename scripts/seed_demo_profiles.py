import random
import string

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.profile import Profile


def _random_uuid(db):
    while True:
        candidate = "".join(random.choices(string.ascii_uppercase + string.digits, k=8))
        exists = db.query(Profile).filter(Profile.uuid == candidate).first()
        if not exists:
            return candidate


def seed_demo_profiles():
    demo_profiles = [
        {
            "first_name": "Aanya",
            "last_name": "Sharma",
            "gender": "female",
            "age": 25,
            "city": "Mumbai",
            "occupation": "Software Engineer",
            "education": "BTech",
            "religion": "Hindu",
            "bio": "Loves travel, books, and meaningful conversations.",
            "image": "https://i.pravatar.cc/600?img=47",
        },
        {
            "first_name": "Priya",
            "last_name": "Verma",
            "gender": "female",
            "age": 27,
            "city": "Delhi",
            "occupation": "Doctor",
            "education": "MBBS",
            "religion": "Hindu",
            "bio": "Family oriented and passionate about health and wellness.",
            "image": "https://i.pravatar.cc/600?img=32",
        },
        {
            "first_name": "Sneha",
            "last_name": "Iyer",
            "gender": "female",
            "age": 26,
            "city": "Bengaluru",
            "occupation": "Product Designer",
            "education": "BDes",
            "religion": "Hindu",
            "bio": "Creative soul who enjoys art, coffee, and long drives.",
            "image": "https://i.pravatar.cc/600?img=23",
        },
        {
            "first_name": "Nisha",
            "last_name": "Khan",
            "gender": "female",
            "age": 28,
            "city": "Hyderabad",
            "occupation": "Marketing Manager",
            "education": "MBA",
            "religion": "Muslim",
            "bio": "Looking for a respectful and cheerful life partner.",
            "image": "https://i.pravatar.cc/600?img=44",
        },
        {
            "first_name": "Ritika",
            "last_name": "Patel",
            "gender": "female",
            "age": 24,
            "city": "Ahmedabad",
            "occupation": "Chartered Accountant",
            "education": "CA",
            "religion": "Hindu",
            "bio": "Simple, ambitious, and strongly connected to traditions.",
            "image": "https://i.pravatar.cc/600?img=49",
        },
        {
            "first_name": "Arjun",
            "last_name": "Mehta",
            "gender": "male",
            "age": 29,
            "city": "Pune",
            "occupation": "Senior Developer",
            "education": "MTech",
            "religion": "Hindu",
            "bio": "Fitness enthusiast and technology lover.",
            "image": "https://i.pravatar.cc/600?img=15",
        },
        {
            "first_name": "Rohit",
            "last_name": "Singh",
            "gender": "male",
            "age": 30,
            "city": "Lucknow",
            "occupation": "Civil Engineer",
            "education": "BTech",
            "religion": "Hindu",
            "bio": "Grounded personality with modern values.",
            "image": "https://i.pravatar.cc/600?img=12",
        },
        {
            "first_name": "Karan",
            "last_name": "Malhotra",
            "gender": "male",
            "age": 31,
            "city": "Chandigarh",
            "occupation": "Business Owner",
            "education": "BBA",
            "religion": "Sikh",
            "bio": "Entrepreneurial mindset and family-first approach.",
            "image": "https://i.pravatar.cc/600?img=11",
        },
        {
            "first_name": "Aditya",
            "last_name": "Nair",
            "gender": "male",
            "age": 27,
            "city": "Kochi",
            "occupation": "Data Analyst",
            "education": "MSc",
            "religion": "Christian",
            "bio": "Calm, thoughtful, and loves music and nature.",
            "image": "https://i.pravatar.cc/600?img=18",
        },
        {
            "first_name": "Vikram",
            "last_name": "Joshi",
            "gender": "male",
            "age": 28,
            "city": "Jaipur",
            "occupation": "Architect",
            "education": "BArch",
            "religion": "Hindu",
            "bio": "Design-minded and passionate about meaningful relationships.",
            "image": "https://i.pravatar.cc/600?img=19",
        },
    ]

    db = SessionLocal()
    created = 0
    skipped = 0

    try:
        for idx, item in enumerate(demo_profiles, start=1):
            email = f"demo.{item['first_name'].lower()}.{item['last_name'].lower()}@humtum.app"
            existing = db.query(Profile).filter(Profile.email == email).first()
            if existing:
                skipped += 1
                continue

            phone = f"900000{idx:04d}"
            full_name = f"{item['first_name']} {item['last_name']}"
            profile = Profile(
                uuid=_random_uuid(db),
                full_name=full_name,
                first_name=item['first_name'],
                last_name=item['last_name'],
                email=email,
                phone=phone,
                hashed_password=hash_password("Demo@123"),
                is_verified=True,
                gender=item['gender'],
                age=item['age'],
                city=item['city'],
                occupation=item['occupation'],
                education=item['education'],
                religion=item['religion'],
                marital_status="Never Married",
                nationality="Indian",
                cover_photo_url=item['image'],
                bio=item['bio'],
                profile_managed_by="Self",
            )
            db.add(profile)
            created += 1

        db.commit()
        print(f"seeded_demo_profiles created={created} skipped={skipped}")
    finally:
        db.close()


if __name__ == "__main__":
    seed_demo_profiles()
