"""Seller-owned listings and private buyer/seller conversations."""

import json
from io import BytesIO
from pathlib import Path
from statistics import median
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, Response
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel, Field, ValidationInfo, field_validator

from server.auth import current_user
from server.db import connect


router = APIRouter(prefix="/api/v1")
MEDIA_DIR = Path(__file__).resolve().parents[1] / "data/marketplace-uploads"
MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_PHOTOS = 5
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
    mileage_km: int = Field(ge=0, le=1_000_000)
    transmission: Literal["automatic", "manual", "cvt", "other"]
    fuel_type: Literal["gasoline", "diesel", "hybrid", "electric", "other"]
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
def marketplace_listings(
    limit: int = Query(24, ge=1, le=50), tag_id: str | None = None,
    transmission: Literal["automatic", "manual", "cvt", "other"] | None = None,
    fuel_type: Literal["gasoline", "diesel", "hybrid", "electric", "other"] | None = None,
    max_mileage_km: int | None = Query(None, ge=0, le=1_000_000),
):
    if tag_id is not None and tag_id not in COMMON_TAG_IDS:
        raise HTTPException(422, "Unknown seller tag")
    with connect() as connection:
        rows = connection.execute(
            """SELECT l.id, l.make, l.model, l.year, l.mileage_km, l.transmission, l.fuel_type,
                      l.asking_price_centavos, l.location, l.description, l.tag_ids, l.created_at,
                      (l.photo_file IS NOT NULL OR jsonb_array_length(l.photo_files) > 0) AS has_photo,
                      CASE WHEN jsonb_array_length(l.photo_files) > 0 THEN jsonb_array_length(l.photo_files)
                           WHEN l.photo_file IS NOT NULL THEN 1 ELSE 0 END AS photo_count,
                      p.display_name AS seller_name
               FROM marketplace_listings l JOIN marketplace_profiles p ON p.user_id = l.seller_id
               WHERE l.status = 'active' AND (%s::jsonb IS NULL OR l.tag_ids @> %s::jsonb)
                 AND (%s::text IS NULL OR l.transmission = %s)
                 AND (%s::text IS NULL OR l.fuel_type = %s)
                 AND (%s::integer IS NULL OR l.mileage_km <= %s)
               ORDER BY l.created_at DESC, l.id DESC LIMIT %s""",
            (json.dumps([tag_id]) if tag_id else None, json.dumps([tag_id]) if tag_id else None,
             transmission, transmission, fuel_type, fuel_type, max_mileage_km, max_mileage_km, limit),
        ).fetchall()
    return {"data": rows}


@router.get("/marketplace/listings/{listing_id}")
def marketplace_listing_detail(listing_id: UUID):
    with connect() as connection:
        row = connection.execute(
            """SELECT l.id, l.make, l.model, l.year, l.mileage_km, l.transmission, l.fuel_type,
                      l.asking_price_centavos, l.location, l.description, l.tag_ids, l.created_at,
                      (l.photo_file IS NOT NULL OR jsonb_array_length(l.photo_files) > 0) AS has_photo,
                      CASE WHEN jsonb_array_length(l.photo_files) > 0 THEN jsonb_array_length(l.photo_files)
                           WHEN l.photo_file IS NOT NULL THEN 1 ELSE 0 END AS photo_count,
                      p.display_name AS seller_name
               FROM marketplace_listings l JOIN marketplace_profiles p ON p.user_id = l.seller_id
               WHERE l.id = %s AND l.status = 'active'""", (listing_id,)
        ).fetchone()
    if not row:
        raise HTTPException(404, "Listing not found")
    return {"data": row}


@router.get("/marketplace/listings/{listing_id}/price-context")
def listing_price_context(listing_id: UUID):
    with connect() as connection:
        listing = connection.execute(
            "SELECT make, model, year FROM marketplace_listings WHERE id = %s AND status = 'active'",
            (listing_id,),
        ).fetchone()
        if not listing:
            raise HTTPException(404, "Listing not found")
        family = listing["model"].split()[0]
        year_min, year_max = max(1900, listing["year"] - 3), min(2100, listing["year"] + 3)
        version = connection.execute(
            "SELECT version, observed_on FROM dataset_versions ORDER BY imported_at DESC LIMIT 1"
        ).fetchone()
        rows = connection.execute(
            """SELECT asking_price_centavos FROM vehicle_listings
               WHERE dataset_version = %s AND lower(make) = lower(%s)
                 AND lower(split_part(model, ' ', 1)) = lower(%s)
                 AND year BETWEEN %s AND %s""",
            (version["version"] if version else None, listing["make"], family, year_min, year_max),
        ).fetchall()
    prices = [row["asking_price_centavos"] for row in rows]
    enough = len(prices) >= 10
    return {"data": {
        "make": listing["make"], "model_family": family, "year_min": year_min, "year_max": year_max,
        "listing_count": len(prices), "as_of": version["observed_on"] if version else None,
        "dataset_version": version["version"] if version else None, "price_type": "asking",
        "suppressed": not enough, "median_centavos": round(median(prices)) if enough else None,
        "min_centavos": min(prices) if enough else None,
        "max_centavos": max(prices) if enough else None,
    }}


@router.post("/marketplace/listings", status_code=201)
def create_listing(payload: ListingIn, user_id: UUID = Depends(current_user)):
    with connect() as connection:
        require_role(connection, user_id, "seller")
        row = connection.execute(
            """INSERT INTO marketplace_listings
                 (id, seller_id, make, model, year, mileage_km, transmission, fuel_type,
                  asking_price_centavos, location, description, tag_ids)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb)
               RETURNING id, make, model, year, mileage_km, transmission, fuel_type,
                         asking_price_centavos, location, description, tag_ids, created_at,
                         false AS has_photo, 0 AS photo_count""",
            (uuid4(), user_id, payload.make.strip(), payload.model.strip(), payload.year,
             payload.mileage_km, payload.transmission, payload.fuel_type,
             payload.asking_price_centavos, payload.location.strip(), payload.description.strip(), json.dumps(payload.tag_ids)),
        ).fetchone()
    return {"data": row}


@router.get("/me/listings")
def my_listings(user_id: UUID = Depends(current_user)):
    with connect() as connection:
        require_role(connection, user_id, "seller")
        rows = connection.execute(
            "SELECT id, make, model, year, mileage_km, transmission, fuel_type, asking_price_centavos, "
            "location, description, tag_ids, status, "
            "(photo_file IS NOT NULL OR jsonb_array_length(photo_files) > 0) AS has_photo, "
            "CASE WHEN jsonb_array_length(photo_files) > 0 THEN jsonb_array_length(photo_files) "
            "WHEN photo_file IS NOT NULL THEN 1 ELSE 0 END AS photo_count, created_at "
            "FROM marketplace_listings WHERE seller_id = %s ORDER BY created_at DESC", (user_id,)
        ).fetchall()
    return {"data": rows}


@router.put("/marketplace/listings/{listing_id}")
def edit_listing(listing_id: UUID, payload: ListingEditIn, user_id: UUID = Depends(current_user)):
    with connect() as connection:
        require_role(connection, user_id, "seller")
        row = connection.execute(
            """UPDATE marketplace_listings
               SET make = %s, model = %s, year = %s, mileage_km = %s,
                   transmission = %s, fuel_type = %s, asking_price_centavos = %s,
                   location = %s, description = %s, tag_ids = %s::jsonb, status = %s
               WHERE id = %s AND seller_id = %s
               RETURNING id, make, model, year, mileage_km, transmission, fuel_type,
                         asking_price_centavos, location, description, tag_ids, status,
                         (photo_file IS NOT NULL OR jsonb_array_length(photo_files) > 0) AS has_photo""",
            (payload.make, payload.model, payload.year, payload.mileage_km,
             payload.transmission, payload.fuel_type, payload.asking_price_centavos,
             payload.location, payload.description, json.dumps(payload.tag_ids), payload.status, listing_id, user_id),
        ).fetchone()
    if not row:
        raise HTTPException(404, "Listing not found")
    return {"data": row}


@router.post("/marketplace/listings/{listing_id}/photo")
def upload_listing_photo(listing_id: UUID, photo: UploadFile = File(...), user_id: UUID = Depends(current_user)):
    return replace_listing_photos(listing_id, [photo], user_id)


@router.post("/marketplace/listings/{listing_id}/photos")
def upload_listing_photos(listing_id: UUID, photos: list[UploadFile] = File(...), user_id: UUID = Depends(current_user)):
    return replace_listing_photos(listing_id, photos, user_id)


def replace_listing_photos(listing_id: UUID, photos: list[UploadFile], user_id: UUID):
    if not 1 <= len(photos) <= MAX_PHOTOS:
        raise HTTPException(422, f"Choose 1 to {MAX_PHOTOS} photos")
    with connect() as connection:
        require_role(connection, user_id, "seller")
        listing = connection.execute(
            "SELECT photo_file, photo_files FROM marketplace_listings WHERE id = %s AND seller_id = %s",
            (listing_id, user_id),
        ).fetchone()
    if not listing:
        raise HTTPException(404, "Listing not found")
    prepared = []
    for photo in photos:
        raw = photo.file.read(MAX_UPLOAD_BYTES + 1)
        if len(raw) > MAX_UPLOAD_BYTES:
            raise HTTPException(413, "Each photo must be at most 5 MB")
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
                prepared.append(output.getvalue())
        except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError):
            raise HTTPException(422, "Choose valid JPEG, PNG, or WebP photos")
    filenames = [f"{listing_id}-{uuid4().hex}.jpg" for _ in prepared]
    with connect() as connection:
        for filename, image_bytes in zip(filenames, prepared):
            connection.execute(
                "INSERT INTO marketplace_photo_blobs (filename, content) VALUES (%s, %s)",
                (filename, image_bytes),
            )
        row = connection.execute(
            """UPDATE marketplace_listings SET photo_file = %s, photo_files = %s::jsonb
               WHERE id = %s AND seller_id = %s RETURNING id""",
            (filenames[0], json.dumps(filenames), listing_id, user_id),
        ).fetchone()
        if not row:
            raise HTTPException(404, "Listing not found")
        old_filenames = set(listing["photo_files"] + ([listing["photo_file"]] if listing["photo_file"] else []))
        for filename in old_filenames:
            connection.execute("DELETE FROM marketplace_photo_blobs WHERE filename = %s", (filename,))
    for filename in old_filenames:
        old = (MEDIA_DIR / filename).resolve()
        if old.is_relative_to(MEDIA_DIR.resolve()):
            old.unlink(missing_ok=True)
    return {"data": {"photo_count": len(filenames), "photo_url": f"/api/v1/marketplace/listings/{listing_id}/photo"}}


@router.get("/marketplace/listings/{listing_id}/photo")
def listing_photo(listing_id: UUID, index: int = Query(0, ge=0, le=4)):
    with connect() as connection:
        row = connection.execute(
            "SELECT photo_file, photo_files FROM marketplace_listings WHERE id = %s AND status = 'active'",
            (listing_id,),
        ).fetchone()
    if not row:
        raise HTTPException(404, "Photo unavailable")
    files = row["photo_files"] or ([row["photo_file"]] if row["photo_file"] else [])
    if index >= len(files):
        raise HTTPException(404, "Photo unavailable")
    with connect() as connection:
        stored = connection.execute(
            "SELECT content FROM marketplace_photo_blobs WHERE filename = %s", (files[index],)
        ).fetchone()
    if stored:
        return Response(bytes(stored["content"]), media_type="image/jpeg", headers={"Cache-Control": "no-store"})
    path = (MEDIA_DIR / files[index]).resolve()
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
