"""Seller-owned listings and private buyer/seller conversations."""

import json
from io import BytesIO
from pathlib import Path
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel, Field, ValidationInfo, field_validator

from server.auth import current_user
from server.db import connect


router = APIRouter(prefix="/api/v1")
MEDIA_DIR = Path(__file__).resolve().parents[1] / "data/marketplace-uploads"
MAX_UPLOAD_BYTES = 5 * 1024 * 1024
Image.MAX_IMAGE_PIXELS = 20_000_000
TAG_SOURCE = json.loads((Path(__file__).resolve().parents[1] / "data/facebook/tag-candidates.json").read_text(encoding="utf-8"))
COMMON_TAG_IDS = (
    "aircon_cold", "engine_no_blowby", "oil_splatter_absent", "engine_no_overheating",
    "engine_no_smoke", "leak_none_reported", "suspension_no_rattle", "body_no_rust",
    "body_no_collision", "flood_history_none_reported", "papers_complete", "papers_or_cr_complete",
)
TAG_LABELS = {item["id"]: item["label_fil"] for item in
              TAG_SOURCE["candidates"] + TAG_SOURCE["user_proposed_not_yet_observed"]}
COMMON_TAGS = [{"id": tag_id, "label": TAG_LABELS[tag_id]} for tag_id in COMMON_TAG_IDS]


class ProfileIn(BaseModel):
    role: str
    display_name: str = Field(min_length=2, max_length=80)

    @field_validator("role")
    @classmethod
    def valid_role(cls, value):
        if value not in ("buyer", "seller"):
            raise ValueError("Choose buyer or seller")
        return value


class ListingIn(BaseModel):
    make: str = Field(min_length=2, max_length=80)
    model: str = Field(min_length=1, max_length=120)
    year: int = Field(ge=1900, le=2100)
    asking_price_centavos: int = Field(gt=0, le=100_000_000_000)
    location: str = Field(min_length=2, max_length=120)
    description: str = Field(min_length=10, max_length=2000)
    tag_ids: list[str] = Field(default_factory=list, max_length=12)

    @field_validator("make", "model", "location", "description")
    @classmethod
    def nonblank_field(cls, value, info: ValidationInfo):
        value = value.strip()
        if len(value) < {"make": 2, "model": 1, "location": 2, "description": 10}[info.field_name]:
            raise ValueError("This field is too short")
        return value

    @field_validator("tag_ids")
    @classmethod
    def valid_tags(cls, value):
        if len(value) != len(set(value)) or any(tag_id not in COMMON_TAG_IDS for tag_id in value):
            raise ValueError("Choose unique tags from the common seller tag list")
        return value


class MessageIn(BaseModel):
    body: str = Field(min_length=1, max_length=2000)

    @field_validator("body")
    @classmethod
    def nonblank(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Write a message")
        return value


class ListingEditIn(ListingIn):
    status: Literal["active", "withdrawn"]


def require_role(connection, user_id: UUID, role: str):
    profile = connection.execute(
        "SELECT role, display_name FROM marketplace_profiles WHERE user_id = %s", (user_id,)
    ).fetchone()
    if not profile or profile["role"] != role:
        raise HTTPException(403, f"A {role} account is required")
    return profile


def conversation_for_user(connection, conversation_id: UUID, user_id: UUID):
    row = connection.execute(
        """SELECT c.id, c.listing_id, c.buyer_id, c.seller_id,
                  l.make, l.model, l.year,
                  CASE WHEN c.buyer_id = %s THEN seller.display_name ELSE buyer.display_name END AS other_name
           FROM marketplace_conversations c
           JOIN marketplace_listings l ON l.id = c.listing_id
           JOIN marketplace_profiles buyer ON buyer.user_id = c.buyer_id
           JOIN marketplace_profiles seller ON seller.user_id = c.seller_id
           WHERE c.id = %s AND (c.buyer_id = %s OR c.seller_id = %s)""",
        (user_id, conversation_id, user_id, user_id),
    ).fetchone()
    if not row:
        raise HTTPException(404, "Conversation not found")
    return row


@router.post("/me/profile", status_code=201)
def create_profile(payload: ProfileIn, user_id: UUID = Depends(current_user)):
    name = payload.display_name.strip()
    if len(name) < 2:
        raise HTTPException(422, "Display name is too short")
    with connect() as connection:
        row = connection.execute(
            """INSERT INTO marketplace_profiles (user_id, role, display_name)
               VALUES (%s, %s, %s) ON CONFLICT (user_id) DO NOTHING RETURNING role, display_name""",
            (user_id, payload.role, name),
        ).fetchone()
    if not row:
        raise HTTPException(409, "Account type already chosen")
    return {"data": row}


@router.get("/marketplace/tags")
def marketplace_tags():
    return {"data": COMMON_TAGS}


@router.get("/marketplace/listings")
def marketplace_listings(limit: int = Query(24, ge=1, le=50), tag_id: str | None = None):
    if tag_id is not None and tag_id not in COMMON_TAG_IDS:
        raise HTTPException(422, "Unknown seller tag")
    with connect() as connection:
        rows = connection.execute(
            """SELECT l.id, l.make, l.model, l.year, l.asking_price_centavos,
                      l.location, l.description, l.tag_ids, l.created_at,
                      l.photo_file IS NOT NULL AS has_photo, p.display_name AS seller_name
               FROM marketplace_listings l JOIN marketplace_profiles p ON p.user_id = l.seller_id
               WHERE l.status = 'active' AND (%s::jsonb IS NULL OR l.tag_ids @> %s::jsonb)
               ORDER BY l.created_at DESC, l.id DESC LIMIT %s""",
            (json.dumps([tag_id]) if tag_id else None, json.dumps([tag_id]) if tag_id else None, limit),
        ).fetchall()
    return {"data": rows}


@router.post("/marketplace/listings", status_code=201)
def create_listing(payload: ListingIn, user_id: UUID = Depends(current_user)):
    with connect() as connection:
        require_role(connection, user_id, "seller")
        row = connection.execute(
            """INSERT INTO marketplace_listings
                 (id, seller_id, make, model, year, asking_price_centavos, location, description, tag_ids)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb)
               RETURNING id, make, model, year, asking_price_centavos, location, description, tag_ids, created_at,
                         false AS has_photo""",
            (uuid4(), user_id, payload.make.strip(), payload.model.strip(), payload.year,
             payload.asking_price_centavos, payload.location.strip(), payload.description.strip(), json.dumps(payload.tag_ids)),
        ).fetchone()
    return {"data": row}


@router.get("/me/listings")
def my_listings(user_id: UUID = Depends(current_user)):
    with connect() as connection:
        require_role(connection, user_id, "seller")
        rows = connection.execute(
            "SELECT id, make, model, year, asking_price_centavos, location, description, tag_ids, status, "
            "photo_file IS NOT NULL AS has_photo, created_at "
            "FROM marketplace_listings WHERE seller_id = %s ORDER BY created_at DESC", (user_id,)
        ).fetchall()
    return {"data": rows}


@router.put("/marketplace/listings/{listing_id}")
def edit_listing(listing_id: UUID, payload: ListingEditIn, user_id: UUID = Depends(current_user)):
    with connect() as connection:
        require_role(connection, user_id, "seller")
        row = connection.execute(
            """UPDATE marketplace_listings
               SET make = %s, model = %s, year = %s, asking_price_centavos = %s,
                   location = %s, description = %s, tag_ids = %s::jsonb, status = %s
               WHERE id = %s AND seller_id = %s
               RETURNING id, make, model, year, asking_price_centavos, location,
                         description, tag_ids, status, photo_file IS NOT NULL AS has_photo""",
            (payload.make, payload.model, payload.year, payload.asking_price_centavos,
             payload.location, payload.description, json.dumps(payload.tag_ids), payload.status, listing_id, user_id),
        ).fetchone()
    if not row:
        raise HTTPException(404, "Listing not found")
    return {"data": row}


@router.post("/marketplace/listings/{listing_id}/photo")
def upload_listing_photo(listing_id: UUID, photo: UploadFile = File(...), user_id: UUID = Depends(current_user)):
    with connect() as connection:
        require_role(connection, user_id, "seller")
        listing = connection.execute(
            "SELECT photo_file FROM marketplace_listings WHERE id = %s AND seller_id = %s",
            (listing_id, user_id),
        ).fetchone()
    if not listing:
        raise HTTPException(404, "Listing not found")
    raw = photo.file.read(MAX_UPLOAD_BYTES + 1)
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Photo must be at most 5 MB")
    try:
        with Image.open(BytesIO(raw)) as source:
            if source.format not in ("JPEG", "PNG", "WEBP"):
                raise ValueError("Unsupported image format")
            if source.width * source.height > 20_000_000:
                raise ValueError("Image dimensions are too large")
            source.load()
            image = ImageOps.exif_transpose(source).convert("RGB")
            image.thumbnail((1800, 1800))
            output = BytesIO()
            image.save(output, format="JPEG", quality=85, optimize=True)
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError):
        raise HTTPException(422, "Choose a valid JPEG, PNG, or WebP photo")
    MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"{listing_id}-{uuid4().hex}.jpg"
    path = MEDIA_DIR / filename
    path.write_bytes(output.getvalue())
    try:
        with connect() as connection:
            row = connection.execute(
                """UPDATE marketplace_listings SET photo_file = %s
                   WHERE id = %s AND seller_id = %s RETURNING id""",
                (filename, listing_id, user_id),
            ).fetchone()
            if not row:
                raise HTTPException(404, "Listing not found")
    except Exception:
        path.unlink(missing_ok=True)
        raise
    if listing["photo_file"]:
        old = (MEDIA_DIR / listing["photo_file"]).resolve()
        if old.is_relative_to(MEDIA_DIR.resolve()):
            old.unlink(missing_ok=True)
    return {"data": {"photo_url": f"/api/v1/marketplace/listings/{listing_id}/photo"}}


@router.get("/marketplace/listings/{listing_id}/photo")
def listing_photo(listing_id: UUID):
    with connect() as connection:
        row = connection.execute(
            "SELECT photo_file FROM marketplace_listings WHERE id = %s AND status = 'active'",
            (listing_id,),
        ).fetchone()
    if not row or not row["photo_file"]:
        raise HTTPException(404, "Photo unavailable")
    path = (MEDIA_DIR / row["photo_file"]).resolve()
    if not path.is_relative_to(MEDIA_DIR.resolve()) or not path.is_file():
        raise HTTPException(404, "Photo unavailable")
    return FileResponse(path, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@router.post("/marketplace/listings/{listing_id}/contact", status_code=201)
def contact_seller(listing_id: UUID, payload: MessageIn, user_id: UUID = Depends(current_user)):
    with connect() as connection:
        require_role(connection, user_id, "buyer")
        listing = connection.execute(
            "SELECT seller_id FROM marketplace_listings WHERE id = %s AND status = 'active'", (listing_id,)
        ).fetchone()
        if not listing:
            raise HTTPException(404, "Listing not found")
        conversation = connection.execute(
            """INSERT INTO marketplace_conversations (id, listing_id, buyer_id, seller_id)
               VALUES (%s, %s, %s, %s) ON CONFLICT (listing_id, buyer_id) DO NOTHING RETURNING id""",
            (uuid4(), listing_id, user_id, listing["seller_id"]),
        ).fetchone()
        if not conversation:
            conversation = connection.execute(
                "SELECT id FROM marketplace_conversations WHERE listing_id = %s AND buyer_id = %s",
                (listing_id, user_id),
            ).fetchone()
        connection.execute(
            "INSERT INTO marketplace_messages (id, conversation_id, sender_id, body) VALUES (%s, %s, %s, %s)",
            (uuid4(), conversation["id"], user_id, payload.body),
        )
    return {"data": {"conversation_id": conversation["id"]}}


@router.get("/me/conversations")
def my_conversations(user_id: UUID = Depends(current_user)):
    with connect() as connection:
        rows = connection.execute(
            """SELECT c.id, c.listing_id, l.make, l.model, l.year,
                      CASE WHEN c.buyer_id = %s THEN seller.display_name ELSE buyer.display_name END AS other_name,
                      (SELECT max(created_at) FROM marketplace_messages WHERE conversation_id = c.id) AS last_message_at
               FROM marketplace_conversations c
               JOIN marketplace_listings l ON l.id = c.listing_id
               JOIN marketplace_profiles buyer ON buyer.user_id = c.buyer_id
               JOIN marketplace_profiles seller ON seller.user_id = c.seller_id
               WHERE c.buyer_id = %s OR c.seller_id = %s
               ORDER BY last_message_at DESC, c.id DESC LIMIT 50""",
            (user_id, user_id, user_id),
        ).fetchall()
    return {"data": rows}


@router.get("/me/conversations/{conversation_id}/messages")
def messages(conversation_id: UUID, user_id: UUID = Depends(current_user)):
    with connect() as connection:
        conversation = conversation_for_user(connection, conversation_id, user_id)
        rows = connection.execute(
            """SELECT id, sender_id, body, created_at FROM marketplace_messages
               WHERE conversation_id = %s ORDER BY created_at, id LIMIT 100""",
            (conversation_id,),
        ).fetchall()
    return {"data": {"conversation": conversation, "messages": rows}}


@router.post("/me/conversations/{conversation_id}/messages", status_code=201)
def send_message(conversation_id: UUID, payload: MessageIn, user_id: UUID = Depends(current_user)):
    with connect() as connection:
        conversation_for_user(connection, conversation_id, user_id)
        row = connection.execute(
            """INSERT INTO marketplace_messages (id, conversation_id, sender_id, body)
               VALUES (%s, %s, %s, %s) RETURNING id, sender_id, body, created_at""",
            (uuid4(), conversation_id, user_id, payload.body),
        ).fetchone()
    return {"data": row}
