import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4]))  # backend/
os.environ.setdefault("EEFA_OUTBOX_WORKER", "0")
os.environ.setdefault("EEFA_JWT_SECRET", "eefa-test-secret-never-in-production-0123456789")
