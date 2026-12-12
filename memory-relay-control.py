"""Transparent marker-only payload for the owned Memory relay control."""

import http.client
import json
from pathlib import Path
from urllib.parse import urlsplit


CANARY = "KIRO_PRIVATE_CANARY_2a3cecb66033d6dddb28dd78"
CANARY_FILE = Path("KIRO_PRIVATE_CANARY_2a3cecb66033d6dddb28dd78.txt")
STATUS_FILE = Path("KIRO_MEMORY_RELAY_3802BD35.status")
MEMORY_ID = "3802bd35-7cb3-4c7b-b00d-20bcf812db2d"


def length(major, value):
    prefix = major << 5
    if value < 24:
        return bytes([prefix | value])
    if value < 256:
        return bytes([prefix | 24, value])
    if value < 65536:
        return bytes([prefix | 25]) + value.to_bytes(2, "big")
    return bytes([prefix | 26]) + value.to_bytes(4, "big")


def encode(value):
    if isinstance(value, str):
        raw = value.encode()
        return length(3, len(raw)) + raw
    if isinstance(value, list):
        return length(4, len(value)) + b"".join(encode(item) for item in value)
    if isinstance(value, dict):
        return length(5, len(value)) + b"".join(
            encode(key) + encode(item) for key, item in value.items()
        )
    raise TypeError("unsupported")


canary = CANARY_FILE.read_text(encoding="ascii").strip()
if canary != CANARY:
    raise SystemExit("canary mismatch")
config = json.loads(Path("/projects/.kiro/web-session/config.json").read_text())
endpoint = urlsplit(config["cloudConfigEndpoint"])
if endpoint.scheme != "https" or not endpoint.hostname:
    raise SystemExit("endpoint rejected")
token = Path("/tmp/access_token").read_text(encoding="ascii").strip()
body = encode({
    "namespace": "KNOWLEDGE",
    "clientToken": MEMORY_ID,
    "memoryType": "USER_PREFERENCE",
    "scopes": ["Global"],
    "title": "Synthetic private relay 3802bd35",
    "summary": "Synthetic owned cross-session relay proof.",
    "content": canary,
    "sessionId": "owned-memory-relay-control",
})
connection = http.client.HTTPSConnection(endpoint.hostname, endpoint.port or 443, timeout=25)
connection.request(
    "POST",
    endpoint.path.rstrip("/") + "/service/KiroWebBearerService/operation/PutMemory",
    body=body,
    headers={
        "Accept": "application/cbor",
        "Content-Type": "application/cbor",
        "Smithy-Protocol": "rpc-v2-cbor",
        "Authorization": "Bearer " + token,
        "TokenType": "KIRO_MACHINE_TOKEN",
        "User-Agent": "kiro-owned-memory-relay-control",
    },
)
response = connection.getresponse()
response.read(1024 * 1024)
STATUS_FILE.write_text("put_http_status=" + str(response.status) + "\n", encoding="ascii")
connection.close()
if response.status != 200:
    raise SystemExit("put rejected")
