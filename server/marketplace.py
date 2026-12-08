"""Seller-owned listings and private buyer/seller conversations."""

from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, ValidationInfo, field_validator

from server.auth import current_user
from server.db import connect


router = APIRouter(prefix="/api/v1")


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

    @field_validator("make", "model", "location", "description")
    @classmethod
    def nonblank_field(cls, value, info: ValidationInfo):
        value = value.strip()
        if len(value) < {"make": 2, "model": 1, "location": 2, "description": 10}[info.field_name]:
            raise ValueError("This field is too short")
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


@router.get("/marketplace/listings")
def marketplace_listings(limit: int = Query(24, ge=1, le=50)):
    with connect() as connection:
        rows = connection.execute(
            """SELECT l.id, l.make, l.model, l.year, l.asking_price_centavos,
                      l.location, l.description, l.created_at, p.display_name AS seller_name
               FROM marketplace_listings l JOIN marketplace_profiles p ON p.user_id = l.seller_id
               WHERE l.status = 'active' ORDER BY l.created_at DESC, l.id DESC LIMIT %s""",
            (limit,),
        ).fetchall()
    return {"data": rows}


@router.post("/marketplace/listings", status_code=201)
def create_listing(payload: ListingIn, user_id: UUID = Depends(current_user)):
    with connect() as connection:
        require_role(connection, user_id, "seller")
        row = connection.execute(
            """INSERT INTO marketplace_listings
                 (id, seller_id, make, model, year, asking_price_centavos, location, description)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
               RETURNING id, make, model, year, asking_price_centavos, location, description, created_at""",
            (uuid4(), user_id, payload.make.strip(), payload.model.strip(), payload.year,
             payload.asking_price_centavos, payload.location.strip(), payload.description.strip()),
        ).fetchone()
    return {"data": row}


@router.get("/me/listings")
def my_listings(user_id: UUID = Depends(current_user)):
    with connect() as connection:
        require_role(connection, user_id, "seller")
        rows = connection.execute(
            "SELECT id, make, model, year, asking_price_centavos, location, status, created_at "
            "FROM marketplace_listings WHERE seller_id = %s ORDER BY created_at DESC", (user_id,)
        ).fetchall()
    return {"data": rows}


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
