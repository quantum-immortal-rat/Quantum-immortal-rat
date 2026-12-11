"""Create fresh production .env with URL-safe random credentials; never overwrite."""
from pathlib import Path
import secrets
root=Path(__file__).resolve().parents[1];path=root/'.env'
if path.exists():raise SystemExit('.env already exists. Preserve it; configure Docker credentials deliberately rather than overwriting private configuration.')
password=secrets.token_urlsafe(32);token=secrets.token_urlsafe(36)
text=(root/'.env.example').read_text()
text=text.replace('replace-this-password',password).replace('replace-with-a-long-random-token',token)
path.write_text(text,encoding='utf-8')
print('Created private .env with fresh PostgreSQL and operator credentials. IBM credentials are still empty.')
