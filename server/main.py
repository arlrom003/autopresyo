"""Public read API for the reviewed local asking-price snapshot."""

from contextlib import asynccontextmanager
import json
import os
from pathlib import Path
from statistics import mean, median
from urllib.parse import quote

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from psycopg import OperationalError

from server.db import connect
from server.auth import current_user
from server.marketplace import router as marketplace_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Schema migration and seed are explicit setup commands, never request side effects.
    yield


app = FastAPI(title="Auto Presyo API", version="0.1.0", lifespan=lifespan)
app.include_router(marketplace_router)
ROOT = Path(__file__).resolve().parents[1]
TAG_LABELS = {item["id"]: item["label_fil"] for item in json.loads((ROOT / "data/facebook/tag-candidates.json").read_text(encoding="utf-8"))["candidates"]}
PUBLIC_FIELDS = "id, make, model, year, asking_price_centavos, mileage_km, mileage_stated, transmission, fuel, location_stated, source_group, source_post_url, commerce_url, observed_on, claims, issues, tag_ids, quality_flags, price_evidence, local_photo_path"
SORT = {
    "source_order": "id ASC",
    "newest": "year DESC, id ASC",
    "price_asc": "asking_price_centavos ASC, id ASC",
    "price_desc": "asking_price_centavos DESC, id ASC",
    "mileage_asc": "mileage_km ASC NULLS LAST, id ASC",
}


def public_record(row):
    local_photo_path = row.pop("local_photo_path", None)
    row["photo_path"] = Path(local_photo_path).name if local_photo_path else None
    if row["photo_path"] and os.environ.get("SUPABASE_URL"):
        url = f"{os.environ['SUPABASE_URL'].rstrip('/')}/storage/v1/object/public/research-photos/{quote(row['photo_path'])}"
    elif row["photo_path"] and os.environ.get("ALLOW_LOCAL_MEDIA") == "1":
        url = f"/api/v1/vehicles/{row['id']}/photo"
    else:
        url = None
    row["photos"] = [{"url": url, "alt": "Seller listing photo"}] if url else []
    return row


def current_version(connection):
    result = connection.execute(
        "SELECT version, observed_on, source_sha256 FROM dataset_versions ORDER BY imported_at DESC LIMIT 1"
    ).fetchone()
    if not result:
        return {"version": None, "observed_on": None, "source_sha256": None}
    return result


def filters(q, make, model, min_year, max_year, min_price_centavos, max_price_centavos, tag_ids):
    if tag_ids and (len(tag_ids) > 10 or any(len(tag) > 80 for tag in tag_ids)):
        raise HTTPException(422, "Too many or overlong tags")
    if min_year is not None and max_year is not None and min_year > max_year:
        raise HTTPException(422, "min_year must be at most max_year")
    if min_price_centavos is not None and max_price_centavos is not None and min_price_centavos > max_price_centavos:
        raise HTTPException(422, "min_price_centavos must be at most max_price_centavos")
    where = []
    params = []
    if q:
        # Treat the input as text, not a SQL LIKE pattern.
        term = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        where.append("(make ILIKE %s OR model ILIKE %s OR location_stated ILIKE %s)")
        params.extend([f"%{term}%"] * 3)
    for column, value in (("make", make), ("model", model)):
        if value:
            where.append(f"{column} = %s")
            params.append(value)
    for expression, value in (("year >= %s", min_year), ("year <= %s", max_year),
                              ("asking_price_centavos >= %s", min_price_centavos),
                              ("asking_price_centavos <= %s", max_price_centavos)):
        if value is not None:
            where.append(expression)
            params.append(value)
    if tag_ids:
        where.append("tag_ids @> %s::jsonb")
        import json
        params.append(json.dumps(tag_ids))
    return (" WHERE " + " AND ".join(where)) if where else "", params


@app.get("/api/v1/health")
def health():
    try:
        with connect() as connection:
            connection.execute("SELECT 1")
    except (OperationalError, RuntimeError):
        raise HTTPException(503, "Database unavailable")
    return {"data": {"status": "ok"}}


@app.get("/api/v1/catalog")
def catalog():
    with connect() as connection:
        version = current_version(connection)
        rows = connection.execute("SELECT DISTINCT make, model FROM vehicle_listings ORDER BY make, model").fetchall()
        tags = connection.execute("SELECT DISTINCT jsonb_array_elements_text(tag_ids) AS id FROM vehicle_listings ORDER BY id").fetchall()
    return {"data": {"dataset_version": version["version"], "vehicles": rows,
                     "tags": [{"id": row["id"], "label": TAG_LABELS.get(row["id"], row["id"].replace("_", " "))} for row in tags]}}


@app.get("/api/v1/me")
def me(user_id=Depends(current_user)):
    with connect() as connection:
        roles = connection.execute("SELECT role FROM user_roles WHERE user_id = %s", (user_id,)).fetchall()
        profile = connection.execute("SELECT role, display_name FROM marketplace_profiles WHERE user_id = %s", (user_id,)).fetchone()
    return {"data": {"id": str(user_id), "roles": [row["role"] for row in roles] or ["member"], "profile": profile}}


@app.get("/api/v1/vehicles")
def vehicles(
    q: str | None = Query(None, max_length=100),
    make: str | None = Query(None, max_length=80),
    model: str | None = Query(None, max_length=120),
    min_year: int | None = Query(None, ge=1900, le=2100),
    max_year: int | None = Query(None, ge=1900, le=2100),
    min_price_centavos: int | None = Query(None, ge=1),
    max_price_centavos: int | None = Query(None, ge=1),
    tag_ids: list[str] | None = Query(None),
    sort: str = Query("source_order"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
):
    if sort not in SORT:
        raise HTTPException(422, "Unknown sort order")
    where, params = filters(q, make, model, min_year, max_year, min_price_centavos, max_price_centavos, tag_ids)
    with connect() as connection:
        version = current_version(connection)
        count = connection.execute("SELECT count(*) AS n FROM vehicle_listings" + where, params).fetchone()["n"]
        rows = connection.execute(
            f"SELECT {PUBLIC_FIELDS} FROM vehicle_listings" + where + f" ORDER BY {SORT[sort]} LIMIT %s OFFSET %s",
            [*params, page_size, (page - 1) * page_size],
        ).fetchall()
    return {"data": [public_record(row) for row in rows], "meta": {"page": page, "page_size": page_size,
                                  "has_more": page * page_size < count, "total": count,
                                  "dataset_version": version["version"]}}


@app.get("/api/v1/vehicles/{vehicle_id}")
def vehicle_detail(vehicle_id: str):
    with connect() as connection:
        row = connection.execute(
            f"SELECT {PUBLIC_FIELDS} FROM vehicle_listings WHERE id = %s", (vehicle_id,)
        ).fetchone()
    if not row:
        raise HTTPException(404, "Vehicle not found")
    return {"data": public_record(row)}


@app.get("/api/v1/vehicles/{vehicle_id}/photo")
def vehicle_photo(vehicle_id: str):
    if os.environ.get("ALLOW_LOCAL_MEDIA") != "1":
        raise HTTPException(404, "Photo unavailable")
    with connect() as connection:
        row = connection.execute("SELECT local_photo_path FROM vehicle_listings WHERE id = %s", (vehicle_id,)).fetchone()
    if not row or not row["local_photo_path"]:
        raise HTTPException(404, "Photo unavailable")
    path = (ROOT / row["local_photo_path"]).resolve()
    photos_dir = (ROOT / "data/facebook/photos").resolve()
    if not path.is_relative_to(photos_dir) or not path.is_file():
        raise HTTPException(404, "Photo unavailable")
    return FileResponse(path, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=3600"})


@app.get("/api/v1/statistics")
def statistics(
    q: str | None = Query(None, max_length=100),
    make: str | None = Query(None, max_length=80),
    model: str | None = Query(None, max_length=120),
    min_year: int | None = Query(None, ge=1900, le=2100),
    max_year: int | None = Query(None, ge=1900, le=2100),
    min_price_centavos: int | None = Query(None, ge=1),
    max_price_centavos: int | None = Query(None, ge=1),
    tag_ids: list[str] | None = Query(None),
):
    where, params = filters(q, make, model, min_year, max_year, min_price_centavos, max_price_centavos, tag_ids)
    with connect() as connection:
        version = current_version(connection)
        rows = connection.execute("SELECT asking_price_centavos FROM vehicle_listings" + where, params).fetchall()
    prices = [row["asking_price_centavos"] for row in rows]
    suppressed = len(prices) < 10
    return {"data": {
        "dataset_version": version["version"], "as_of": version["observed_on"],
        "price_type": "asking", "listing_count": len(prices),
        "suppressed": suppressed,
        "mean_centavos": round(mean(prices)) if not suppressed else None,
        "median_centavos": round(median(prices)) if not suppressed else None,
        "min_centavos": min(prices) if not suppressed else None,
        "max_centavos": max(prices) if not suppressed else None,
    }}
