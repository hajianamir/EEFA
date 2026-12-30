"""Shared test environment (Phase B): imported by pytest before test modules.

* disables the background outbox worker thread (tests dispatch explicitly);
* pins a deterministic JWT secret so PyJWT length warnings stay quiet.
Per-module EEFA_DB settings (temp files) are set by the test modules
themselves before importing app.main.
"""
import os

os.environ.setdefault("EEFA_OUTBOX_WORKER", "0")
os.environ.setdefault("EEFA_JWT_SECRET", "eefa-test-secret-never-in-production-0123456789")
