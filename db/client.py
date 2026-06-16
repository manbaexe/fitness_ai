import os
import httpx
from config import SUPABASE_URL, SUPABASE_KEY



HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
    "Prefer": "return=representation"
}

# Use Zscaler cert locally if it exists, otherwise use system defaults
_cert_path = os.getenv("SSL_CERT_FILE", r"C:\certs\zscaler.pem")
_verify = _cert_path if os.path.exists(_cert_path) else True

def get_client():
    return httpx.Client(base_url=f"{SUPABASE_URL}/rest/v1", headers=HEADERS, verify=_verify)

def query(table: str, params: dict = None):
    with get_client() as client:
        response = client.get(f"/{table}", params=params or {})
        response.raise_for_status()
        return response.json()

def insert(table: str, data: dict):
    with get_client() as client:
        response = client.post(f"/{table}", json=data)
        response.raise_for_status()
        return response.json()

def update(table: str, match_params: dict, data: dict):
    with get_client() as client:
        response = client.patch(f"/{table}", params=match_params, json=data)
        response.raise_for_status()
        return response.json()

def delete(table: str, match_params: dict):
    with get_client() as client:
        response = client.delete(f"/{table}", params=match_params)
        response.raise_for_status()
        return response.json()
    
        