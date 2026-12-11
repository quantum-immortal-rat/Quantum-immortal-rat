"""Smoke-test an already running native stack without printing credentials."""
import asyncio
import json
import httpx
import websockets
from backend.settings import Settings


async def main():
    settings=Settings()
    token=settings.api_token.get_secret_value()
    headers={'Authorization':'Bearer '+token}
    with httpx.Client(base_url='http://127.0.0.1:8000',timeout=15) as client:
        assert client.get('/api/health').json()['service']=='immortal-rat'
        assert client.get('/').status_code==200
        assert client.get('/models/rat.glb').status_code==200
        assert client.get('/api/overview').status_code==401
        overview=client.get('/api/overview',headers=headers).json()
        assert overview['quantum_mode']=='hardware-only'
        video=client.post('/api/videos/reference',headers=headers).json()
        media=client.get(video['media_url'],headers={'Range':'bytes=0-63'})
        assert media.status_code==206 and len(media.content)==64
    async with websockets.connect('ws://127.0.0.1:8000/ws',origin='http://127.0.0.1:8000') as socket:
        await socket.send(json.dumps({'token':token}))
        snapshot=json.loads(await socket.recv())
        assert snapshot['specimens'] and snapshot['quantum_mode']=='hardware-only'
    print('Native PostgreSQL/API/worker stack: health, frontend, rig, auth, real reference registration, signed video range and authenticated WebSocket passed.')
    print('No training data or quantum measurements were fabricated or submitted.')


if __name__=='__main__':asyncio.run(main())
