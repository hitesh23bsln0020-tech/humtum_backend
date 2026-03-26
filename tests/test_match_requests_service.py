import os
import unittest
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
import app.models  # noqa: F401
from app.models.profile import Profile
from app.services.engagement_service import EngagementService


class MatchRequestServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db_path = Path("./test_match_requests.db")
        cls.engine = create_engine(f"sqlite:///{cls.db_path}", future=True)
        cls.SessionLocal = sessionmaker(bind=cls.engine, autocommit=False, autoflush=False)

    def setUp(self):
        Base.metadata.drop_all(bind=self.engine)
        Base.metadata.create_all(bind=self.engine)
        self.db = self.SessionLocal()

        self.sender = Profile(
            uuid="SND00001",
            full_name="Sender User",
            email="sender@example.com",
            hashed_password="hash",
            is_verified=True,
        )
        self.receiver = Profile(
            uuid="RCV00001",
            full_name="Receiver User",
            email="receiver@example.com",
            hashed_password="hash",
            is_verified=True,
        )
        self.db.add_all([self.sender, self.receiver])
        self.db.commit()
        self.db.refresh(self.sender)
        self.db.refresh(self.receiver)

    def tearDown(self):
        self.db.close()

    @classmethod
    def tearDownClass(cls):
        cls.engine.dispose()
        if cls.db_path.exists():
            try:
                os.remove(cls.db_path)
            except PermissionError:
                pass

    def test_send_and_accept_match_request(self):
        created = EngagementService.send_match_request(
            self.db,
            requester_profile_id=self.sender.id,
            target_profile_id=self.receiver.id,
            message="Hi, let's connect",
        )
        self.assertIsNotNone(created)
        self.assertEqual(created.status, "pending")

        listed = EngagementService.list_match_requests(self.db, requester_profile_id=self.receiver.id)
        self.assertEqual(len(listed), 1)
        self.assertTrue(listed[0].is_incoming)

        accepted = EngagementService.respond_match_request(
            self.db,
            requester_profile_id=self.receiver.id,
            request_id=created.id,
            action="accept",
        )
        self.assertIsNotNone(accepted)
        self.assertEqual(accepted.status, "accepted")

        listed_after = EngagementService.list_match_requests(self.db, requester_profile_id=self.sender.id)
        self.assertEqual(len(listed_after), 1)
        self.assertEqual(listed_after[0].status, "accepted")


if __name__ == "__main__":
    unittest.main()
