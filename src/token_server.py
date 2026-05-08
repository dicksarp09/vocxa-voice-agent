import os
import time

import jwt
from aiohttp import web
from dotenv import load_dotenv

load_dotenv(".env.local")

LIVEKIT_URL = os.environ["LIVEKIT_URL"]
LIVEKIT_API_KEY = os.environ["LIVEKIT_API_KEY"]
LIVEKIT_API_SECRET = os.environ["LIVEKIT_API_SECRET"]
AGENT_NAME = "gert-ti-collection-agent"
TOKEN_TTL = 24 * 3600

counter = 0


def create_token(room_name: str, identity: str) -> str:
    now = int(time.time())
    payload = {
        "exp": now + TOKEN_TTL,
        "nbf": now,
        "iss": LIVEKIT_API_KEY,
        "sub": identity,
        "identity": identity,
        "name": identity,
        "video": {
            "room": room_name,
            "roomJoin": True,
        },
        "roomConfig": {
            "agents": [
                {"agentName": AGENT_NAME},
            ],
        },
    }
    return jwt.encode(payload, LIVEKIT_API_SECRET, algorithm="HS256")


def cors_ok(request):
    if request.method == "OPTIONS":
        return web.Response(
            headers={
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Methods": "GET, OPTIONS",
                "Access-Control-Allow-Headers": "*",
            }
        )
    return None


async def token_handler(request: web.Request) -> web.Response:
    global counter
    preflight = cors_ok(request)
    if preflight:
        return preflight
    counter += 1
    identity = f"caller_{counter}"
    room_name = f"room_{counter}"
    token = create_token(room_name, identity)
    return web.json_response(
        {
            "token": token,
            "url": LIVEKIT_URL,
            "room": room_name,
            "identity": identity,
        },
        headers={"Access-Control-Allow-Origin": "*"},
    )


async def health_handler(request: web.Request) -> web.Response:
    preflight = cors_ok(request)
    if preflight:
        return preflight
    return web.json_response(
        {"status": "ok"},
        headers={"Access-Control-Allow-Origin": "*"},
    )


app = web.Application()
app.router.add_get("/", health_handler)
app.router.add_get("/token", token_handler)

if __name__ == "__main__":
    port = int(os.getenv("PORT", "8080"))
    print(f"Token server running on http://localhost:{port}")
    web.run_app(app, port=port)
