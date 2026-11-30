"""Supabase authentication and membership checks for the MVP access gate."""

import json
import os
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def _load_local_env():
    """Load local settings from .env, with .env.example as a migration fallback."""
    root = os.path.dirname(os.path.dirname(__file__))
    env_path = os.path.join(root, ".env")
    if not os.path.exists(env_path):
        env_path = os.path.join(root, ".env.example")
    if not os.path.exists(env_path):
        return
    try:
        with open(env_path, "r", encoding="utf-8") as env_file:
            for line in env_file:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip().strip("\"'")
                if key and key not in os.environ:
                    os.environ[key] = value
    except OSError:
        return


_load_local_env()


class AuthError(Exception):
    """Raised when Supabase rejects authentication or membership validation."""


class SupabaseAuthService:
    def __init__(self, url=None, anon_key=None, timeout=12):
        raw_url = (url or os.getenv("SUPABASE_URL", "")).rstrip("/")
        for suffix in ("/rest/v1", "/auth/v1"):
            if raw_url.endswith(suffix):
                raw_url = raw_url[:-len(suffix)]
        self.url = raw_url.rstrip("/")
        self.anon_key = anon_key or os.getenv("SUPABASE_ANON_KEY", "")
        self.timeout = timeout
        self.session = None

    @property
    def configured(self):
        return bool(self.url and self.anon_key)

    def _request(self, endpoint, method="GET", payload=None, query=None, token=None):
        if not self.configured:
            raise AuthError("Supabase no esta configurado")
        url = f"{self.url}/{endpoint.lstrip('/')}"
        if query:
            url = f"{url}?{urlencode(query)}"
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        headers = {
            "apikey": self.anon_key,
            "Content-Type": "application/json",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        request = Request(url, data=body, headers=headers, method=method)
        try:
            with urlopen(request, timeout=self.timeout) as response:
                data = response.read().decode("utf-8")
                return json.loads(data) if data else {}
        except HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            try:
                detail = json.loads(detail).get("msg") or json.loads(detail).get("message")
            except (TypeError, ValueError):
                pass
            raise AuthError(detail or "Supabase rechazo la solicitud") from error
        except URLError as error:
            raise AuthError(f"No se pudo conectar con Supabase: {error.reason}") from error

    def login(self, email, password):
        """Authenticate a user and require an active, non-expired membership."""
        response = self._request(
            "/auth/v1/token",
            method="POST",
            query={"grant_type": "password"},
            payload={"email": email, "password": password},
        )
        access_token = response.get("access_token")
        user = response.get("user") or {}
        if not access_token or not user.get("id"):
            raise AuthError("Respuesta de autenticacion invalida")

        memberships = self._request(
            "/rest/v1/memberships",
            query={
                "select": "plan,status,expires_at",
                "user_id": f"eq.{user['id']}",
                "status": "eq.active",
                "limit": "1",
            },
            token=access_token,
        )
        membership = memberships[0] if memberships else None
        if not membership:
            raise AuthError("El usuario no tiene una membresia activa")
        expires_at = membership.get("expires_at")
        if expires_at:
            expiry = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
            if expiry <= datetime.now(timezone.utc):
                raise AuthError("La membresia del usuario esta vencida")

        self.session = {
            "access_token": access_token,
            "user_id": user["id"],
            "email": user.get("email", email),
            "membership": membership,
        }
        return self.session

    def logout(self):
        self.session = None
