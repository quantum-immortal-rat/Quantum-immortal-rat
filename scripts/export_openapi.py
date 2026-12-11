"""Generate the committed API contract without production credentials or data."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from backend.app import create_app
from backend.db import Database
from backend.settings import Settings

ROOT=Path(__file__).resolve().parents[1]
with TemporaryDirectory() as folder:
    settings=Settings(_env_file=None,env='development',database_url='sqlite:///:memory:',storage=Path(folder),api_token='')
    app=create_app(settings,Database(settings.database_url))
    (ROOT/'docs/openapi.json').write_text(json.dumps(app.openapi(),indent=2,sort_keys=True)+'\n',encoding='utf-8')
print('Exported credential-free OpenAPI contract')
