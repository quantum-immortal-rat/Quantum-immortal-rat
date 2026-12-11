from pathlib import Path
from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix='IMMORTAL_', env_file='.env', extra='ignore')
    env: str = 'development'
    database_url: str = 'sqlite:///.data/immortal.db'
    storage: Path = Path('.data')
    project_root: Path = Path('.')
    api_token: SecretStr = SecretStr('')
    allowed_origins: list[str] = ['http://localhost:5173', 'http://127.0.0.1:5173', 'http://localhost:8080']
    import_hosts: list[str] = []
    ibm_api_key: SecretStr = SecretStr('')
    ibm_instance: str = ''
    ibm_plan: str = 'open'
    quantum_mode: str = 'hardware-only'
    upload_limit_bytes: int = 512 * 1024 * 1024
    pose_limit_bytes: int = 64 * 1024 * 1024

    @model_validator(mode='after')
    def production_rules(self):
        if self.quantum_mode != 'hardware-only':
            raise ValueError('Only hardware-only quantum mode is implemented; simulation is not a fallback')
        if self.env == 'production':
            if not self.database_url.startswith('postgresql+psycopg://'):
                raise ValueError('Production requires PostgreSQL with psycopg')
            if len(self.api_token.get_secret_value()) < 32 or 'replace-' in self.api_token.get_secret_value():
                raise ValueError('Production requires a unique API token of at least 32 characters')
            if '*' in self.allowed_origins:
                raise ValueError('Production CORS must use explicit origins')
        return self
