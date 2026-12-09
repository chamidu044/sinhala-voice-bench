"""Shared helpers for the end-to-end bench: LiveKit tokens and room names."""

from __future__ import annotations

import os
import uuid


def livekit_settings() -> tuple[str, str, str]:
    """URL, API key, secret. Defaults match `livekit-server --dev` running on your machine."""
    return (
        os.environ.get("LIVEKIT_URL", "ws://localhost:7880"),
        os.environ.get("LIVEKIT_API_KEY", "devkey"),
        os.environ.get("LIVEKIT_API_SECRET", "secret"),
    )


def make_token(room: str, identity: str) -> str:
    from livekit import api

    _, key, secret = livekit_settings()
    return (
        api.AccessToken(key, secret)
        .with_identity(identity)
        .with_grants(api.VideoGrants(room_join=True, room=room))
        .to_jwt()
    )


def new_room_name(pipeline_id: str) -> str:
    return f"svbench-{pipeline_id}-{uuid.uuid4().hex[:8]}"
