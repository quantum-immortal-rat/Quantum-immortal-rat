"""Start a project-owned PostgreSQL cluster, never an existing system database.
Windows: python scripts/start_local_postgres.py
Use Docker Compose on Linux/macOS or supply your own database URL.
"""
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'.data';PGDATA=DATA/'postgres';PORT=55439
BIN=Path(os.environ.get('IMMORTAL_PG_BIN','C:/Program Files/PostgreSQL/18/bin'))


def main():
    if not (BIN/'initdb.exe').exists():raise SystemExit('PostgreSQL binaries not found. Use Docker Compose or IMMORTAL_PG_BIN.')
    DATA.mkdir(exist_ok=True)
    credentials=DATA/'local-postgres-credentials.json'
    if credentials.exists():creds=json.loads(credentials.read_text())
    else:
        creds={'admin':secrets.token_urlsafe(32),'app':secrets.token_urlsafe(32),'operator':secrets.token_urlsafe(36)}
        credentials.write_text(json.dumps(creds))
    if not (PGDATA/'PG_VERSION').exists():
        if PGDATA.exists() and any(PGDATA.iterdir()):raise SystemExit('Refusing to initialize a non-empty data directory')
        password=DATA/'bootstrap-password.txt';password.write_text(creds['admin'])
        try:subprocess.run([str(BIN/'initdb.exe'),'-D',str(PGDATA),'-U','immortal_bootstrap','--pwfile',str(password),'--auth-host=scram-sha-256','--auth-local=scram-sha-256','--encoding=UTF8','--locale=C'],check=True)
        finally:password.unlink(missing_ok=True)
    status=subprocess.run([str(BIN/'pg_ctl.exe'),'-D',str(PGDATA),'status'],capture_output=True)
    if status.returncode!=0:
        with socket.socket() as probe:
            if probe.connect_ex(('127.0.0.1',PORT))==0:raise SystemExit('Port is occupied by another service; refusing to connect')
        subprocess.run([str(BIN/'pg_ctl.exe'),'-D',str(PGDATA),'-l',str(DATA/'postgres.log'),'-o',f'-h 127.0.0.1 -p {PORT}','-w','start'],check=True)
    import psycopg
    from psycopg import sql
    with psycopg.connect(host='127.0.0.1',port=PORT,user='immortal_bootstrap',password=creds['admin'],dbname='postgres',autocommit=True) as conn:
        if not conn.execute("SELECT 1 FROM pg_roles WHERE rolname='immortal_app'").fetchone():
            conn.execute(sql.SQL('CREATE ROLE immortal_app LOGIN PASSWORD {} NOSUPERUSER NOCREATEDB NOCREATEROLE').format(sql.Literal(creds['app'])))
        if not conn.execute("SELECT 1 FROM pg_database WHERE datname='immortal'").fetchone():conn.execute('CREATE DATABASE immortal OWNER immortal_app')
    env=ROOT/'.env'
    if not env.exists():env.write_text(
        'IMMORTAL_ENV=development\nIMMORTAL_DATABASE_URL=postgresql+psycopg://immortal_app:'+creds['app']+f'@127.0.0.1:{PORT}/immortal\n'
        'IMMORTAL_STORAGE=.data\nIMMORTAL_API_TOKEN='+creds['operator']+'\n'
        'IMMORTAL_ALLOWED_ORIGINS=["http://localhost:8000","http://127.0.0.1:8000","http://localhost:5173","http://127.0.0.1:5173"]\n'
        'IMMORTAL_IBM_API_KEY=\nIMMORTAL_IBM_INSTANCE=\n',encoding='utf-8')
    print('Project PostgreSQL ready on 127.0.0.1:'+str(PORT)+'. Credentials are in ignored .data/ and .env; none were printed.')


if __name__=='__main__':main()
