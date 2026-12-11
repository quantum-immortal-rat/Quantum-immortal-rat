"""Run the API/transaction suite against an isolated PostgreSQL test schema."""
import os
from backend.settings import Settings
import pytest
settings=Settings()
if not settings.database_url.startswith('postgresql'):raise SystemExit('Configure PostgreSQL before this check')
os.environ['IMMORTAL_TEST_DATABASE_URL']=settings.database_url
raise SystemExit(pytest.main(['tests/test_api.py','-q']))
