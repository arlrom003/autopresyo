"""Verify a Supabase Auth access token with the project's Auth server."""

import os
from uuid import UUID

import httpx
from fastapi import Header, HTTPException


def current_user(authorization: str | None = Header(None)) -> UUID:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Sign in required")
    token = authorization[7:].strip()
    if not token or len(token) > 8192:
        raise HTTPException(401, "Invalid access token")
    url = os.environ.get("SUPABASE_URL", "").rstrip("/")
    key = os.environ.get("SUPABASE_PUBLISHABLE_KEY", "")
    if not url.startswith("https://") or not key:
        raise HTTPException(503, "Authentication is not configured")
    try:
        response = httpx.get(
            url + "/auth/v1/user",
            headers={"apikey": key, "Authorization": "Bearer " + token},
            timeout=5.0,
        )
    except httpx.RequestError:
        raise HTTPException(503, "Authentication service unavailable")
    if response.status_code >= 500:
        raise HTTPException(503, "Authentication service unavailable")
    if response.status_code != 200:
        raise HTTPException(401, "Invalid or expired access token")
    try:
        return UUID(response.json()["id"])
    except (KeyError, ValueError, TypeError):
        raise HTTPException(401, "Invalid user identity")
