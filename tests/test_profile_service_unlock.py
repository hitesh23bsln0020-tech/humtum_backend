import os
import unittest
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
import app.models  # noqa: F401
from app.models.profile import Profile
from app.models.unlock import ProfileUnlock, ProfileWallet
from app.services.profile_service import PROFILE_UNLOCK_COST, ProfileService


class ProfileServiceUnlockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db_path = Path("./test_unlock_service.db")
        cls.engine = create_engine(f"sqlite:///{cls.db_path}", future=True)
        cls.SessionLocal = sessionmaker(bind=cls.engine, autocommit=False, autoflush=False)

    def setUp(self):
        Base.metadata.drop_all(bind=self.engine)
        Base.metadata.create_all(bind=self.engine)
        self.db = self.SessionLocal()

        self.requester = Profile(
            uuid="REQ00001",
            full_name="Requester User",
            email="requester@example.com",
            hashed_password="hash",
            is_verified=True,
        )
        self.target = Profile(
            uuid="TGT00001",
            full_name="Target User",
            email="target@example.com",
            hashed_password="hash",
            is_verified=True,
        )
        self.db.add_all([self.requester, self.target])
        self.db.commit()
        self.db.refresh(self.requester)
        self.db.refresh(self.target)

    def tearDown(self):
        self.db.close()

    @classmethod
    def tearDownClass(cls):
        cls.engine.dispose()
        if cls.db_path.exists():
            try:
                os.remove(cls.db_path)
            except PermissionError:
                # On Windows, SQLite file handles may release after process end.
                pass

    def test_unlock_deducts_once_with_same_idempotency_key(self):
        first = ProfileService.unlock_profile_idempotent(
            self.db,
            requester_profile_id=self.requester.id,
            target_profile_id=self.target.id,
            idempotency_key="unlock-key-1",
        )
        self.assertIsNotNone(first)
        self.assertFalse(first.already_unlocked)
        self.assertEqual(first.coins_spent, PROFILE_UNLOCK_COST)

        second = ProfileService.unlock_profile_idempotent(
            self.db,
            requester_profile_id=self.requester.id,
            target_profile_id=self.target.id,
            idempotency_key="unlock-key-1",
        )
        self.assertIsNotNone(second)

        unlock_rows = (
            self.db.query(ProfileUnlock)
            .filter(
                ProfileUnlock.requester_profile_id == self.requester.id,
                ProfileUnlock.target_profile_id == self.target.id,
            )
            .count()
        )
        self.assertEqual(unlock_rows, 1)

        wallet = self.db.query(ProfileWallet).filter(ProfileWallet.profile_id == self.requester.id).first()
        self.assertIsNotNone(wallet)
        self.assertEqual(wallet.coin_balance, 250 - PROFILE_UNLOCK_COST)

    def test_unlock_raises_on_insufficient_balance(self):
        wallet = ProfileWallet(profile_id=self.requester.id, coin_balance=5)
        self.db.add(wallet)
        self.db.commit()

        with self.assertRaises(ValueError):
            ProfileService.unlock_profile_idempotent(
                self.db,
                requester_profile_id=self.requester.id,
                target_profile_id=self.target.id,
                idempotency_key="unlock-key-2",
            )

        unlock_rows = (
            self.db.query(ProfileUnlock)
            .filter(
                ProfileUnlock.requester_profile_id == self.requester.id,
                ProfileUnlock.target_profile_id == self.target.id,
            )
            .count()
        )
        self.assertEqual(unlock_rows, 0)


if __name__ == "__main__":
    unittest.main()
