import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.workers.unlock_expiry_worker import expire_profile_unlocks


if __name__ == "__main__":
    deleted = expire_profile_unlocks()
    print(f"Expired unlock rows deleted: {deleted}")
