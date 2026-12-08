"""Exercise seller ownership and buyer/seller messaging against local PostgreSQL."""

import os
import unittest
from io import BytesIO
from uuid import uuid4

from fastapi.testclient import TestClient
from PIL import Image

from server.auth import current_user
from server.db import connect, migrate
from server.main import app
from server.marketplace import MEDIA_DIR


@unittest.skipUnless(os.environ.get("DATABASE_URL"), "Local PostgreSQL is not configured")
class MarketplaceFlowTests(unittest.TestCase):
    def test_seller_buyer_conversation_is_private(self):
        migrate()
        seller, buyer, outsider = uuid4(), uuid4(), uuid4()
        active = [seller]
        app.dependency_overrides[current_user] = lambda: active[0]
        client = TestClient(app)
        listing_id = conversation_id = None
        try:
            response = client.post("/api/v1/me/profile", json={"role": "seller", "display_name": "Test Seller"})
            self.assertEqual(response.status_code, 201, response.text)
            listing_payload = {
                "make": "Toyota", "model": "Vios", "year": 2019,
                "mileage_km": 52000, "transmission": "automatic", "fuel_type": "gasoline",
                "asking_price_centavos": 45000000, "location": "Pampanga",
                "description": "Test car used for the private message integration check.",
                "tag_ids": ["aircon_cold", "engine_no_blowby"],
            }
            self.assertIn("oil_splatter_absent", [tag["id"] for tag in client.get("/api/v1/marketplace/tags").json()["data"]])
            self.assertEqual(client.post("/api/v1/marketplace/listings", json={**listing_payload, "tag_ids": ["unknown"]}).status_code, 422)
            response = client.post("/api/v1/marketplace/listings", json=listing_payload)
            self.assertEqual(response.status_code, 201, response.text)
            listing_id = response.json()["data"]["id"]
            self.assertIn(listing_id, [row["id"] for row in client.get("/api/v1/marketplace/listings").json()["data"]])
            self.assertIn(listing_id, [row["id"] for row in client.get("/api/v1/marketplace/listings?tag_id=aircon_cold").json()["data"]])
            self.assertIn(listing_id, [row["id"] for row in client.get("/api/v1/marketplace/listings?transmission=automatic&fuel_type=gasoline&max_mileage_km=60000").json()["data"]])
            self.assertNotIn(listing_id, [row["id"] for row in client.get("/api/v1/marketplace/listings?max_mileage_km=50000").json()["data"]])
            self.assertNotIn(listing_id, [row["id"] for row in client.get("/api/v1/marketplace/listings?tag_id=oil_splatter_absent").json()["data"]])
            self.assertEqual(client.get("/api/v1/marketplace/listings?tag_id=unknown").status_code, 422)
            self.assertEqual(client.post(f"/api/v1/marketplace/listings/{listing_id}/photo",
                                         files={"photo": ("bad.txt", b"not an image", "image/png")}).status_code, 422)
            picture = BytesIO()
            Image.new("RGB", (32, 24), "#154b72").save(picture, format="PNG")
            response = client.post(f"/api/v1/marketplace/listings/{listing_id}/photo",
                                   files={"photo": ("car.png", picture.getvalue(), "image/png")})
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual(client.get(f"/api/v1/marketplace/listings/{listing_id}/photo").headers["content-type"], "image/jpeg")
            with connect() as connection:
                connection.execute("UPDATE marketplace_listings SET photo_files = '[]'::jsonb WHERE id = %s", (listing_id,))
            self.assertEqual(client.get(f"/api/v1/marketplace/listings/{listing_id}/photo").status_code, 200)
            self.assertEqual(next(row for row in client.get("/api/v1/marketplace/listings").json()["data"] if row["id"] == listing_id)["photo_count"], 1)
            second = BytesIO()
            Image.new("RGB", (32, 24), "#c78b54").save(second, format="PNG")
            response = client.post(f"/api/v1/marketplace/listings/{listing_id}/photos",
                                   files=[("photos", ("front.png", picture.getvalue(), "image/png")),
                                          ("photos", ("inside.png", second.getvalue(), "image/png"))])
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual(response.json()["data"]["photo_count"], 2)
            self.assertEqual(client.get(f"/api/v1/marketplace/listings/{listing_id}/photo?index=1").headers["content-type"], "image/jpeg")
            self.assertEqual(client.get(f"/api/v1/marketplace/listings/{listing_id}/photo?index=2").status_code, 404)
            self.assertEqual(client.post(f"/api/v1/marketplace/listings/{listing_id}/photos",
                                         files=[("photos", ("bad.txt", b"bad", "image/png"))]).status_code, 422)
            self.assertEqual(client.get(f"/api/v1/marketplace/listings/{listing_id}/photo?index=1").status_code, 200)
            visible = next(row for row in client.get("/api/v1/marketplace/listings").json()["data"] if row["id"] == listing_id)
            self.assertTrue(visible["has_photo"])
            self.assertEqual(visible["photo_count"], 2)
            self.assertEqual(visible["mileage_km"], 52000)
            detail = client.get(f"/api/v1/marketplace/listings/{listing_id}")
            self.assertEqual(detail.status_code, 200, detail.text)
            self.assertEqual(detail.json()["data"]["photo_count"], 2)
            context = client.get(f"/api/v1/marketplace/listings/{listing_id}/price-context")
            self.assertEqual(context.status_code, 200, context.text)
            self.assertEqual(context.json()["data"]["price_type"], "asking")
            self.assertEqual(context.json()["data"]["model_family"], "Vios")
            self.assertEqual(context.json()["data"]["suppressed"], context.json()["data"]["listing_count"] < 10)
            if context.json()["data"]["suppressed"]:
                self.assertIsNone(context.json()["data"]["median_centavos"])
            self.assertEqual(visible["tag_ids"], listing_payload["tag_ids"])
            self.assertEqual(next(row for row in client.get("/api/v1/me/listings").json()["data"] if row["id"] == listing_id)["tag_ids"], listing_payload["tag_ids"])
            changed = {**listing_payload, "description": "Updated test car description with verified ownership.", "tag_ids": ["oil_splatter_absent"], "status": "active"}
            self.assertEqual(client.put(f"/api/v1/marketplace/listings/{listing_id}", json=changed).status_code, 200)
            self.assertIn(listing_id, [row["id"] for row in client.get("/api/v1/marketplace/listings?tag_id=oil_splatter_absent").json()["data"]])

            active[0] = buyer
            self.assertEqual(client.post("/api/v1/me/profile", json={"role": "buyer", "display_name": "Test Buyer"}).status_code, 201)
            self.assertEqual(client.post("/api/v1/marketplace/listings", json=listing_payload).status_code, 403)
            self.assertEqual(client.put(f"/api/v1/marketplace/listings/{listing_id}", json=changed).status_code, 403)
            self.assertEqual(client.post(f"/api/v1/marketplace/listings/{listing_id}/photo",
                                         files={"photo": ("car.png", picture.getvalue(), "image/png")}).status_code, 403)
            response = client.post(f"/api/v1/marketplace/listings/{listing_id}/contact", json={"body": "Is it available?"})
            self.assertEqual(response.status_code, 201, response.text)
            conversation_id = response.json()["data"]["conversation_id"]
            self.assertEqual(len(client.get(f"/api/v1/me/conversations/{conversation_id}/messages").json()["data"]["messages"]), 1)

            active[0] = outsider
            self.assertEqual(client.get(f"/api/v1/me/conversations/{conversation_id}/messages").status_code, 404)
            self.assertEqual(client.post(f"/api/v1/me/conversations/{conversation_id}/messages", json={"body": "Intrusion"}).status_code, 404)

            active[0] = seller
            self.assertEqual(client.post(f"/api/v1/me/conversations/{conversation_id}/messages", json={"body": "Yes, still available."}).status_code, 201)
            self.assertEqual(client.put(f"/api/v1/marketplace/listings/{listing_id}",
                                        json={**changed, "status": "withdrawn"}).status_code, 200)
            self.assertEqual(client.get(f"/api/v1/marketplace/listings/{listing_id}").status_code, 404)
            self.assertEqual(client.get(f"/api/v1/marketplace/listings/{listing_id}/price-context").status_code, 404)
            self.assertEqual(client.get(f"/api/v1/marketplace/listings/{listing_id}/photo").status_code, 404)
            active[0] = buyer
            self.assertEqual(client.post(f"/api/v1/marketplace/listings/{listing_id}/contact",
                                         json={"body": "Another inquiry"}).status_code, 404)
            bodies = [row["body"] for row in client.get(f"/api/v1/me/conversations/{conversation_id}/messages").json()["data"]["messages"]]
            self.assertEqual(bodies, ["Is it available?", "Yes, still available."])
        finally:
            app.dependency_overrides.clear()
            with connect() as connection:
                if conversation_id:
                    connection.execute("DELETE FROM marketplace_messages WHERE conversation_id = %s", (conversation_id,))
                    connection.execute("DELETE FROM marketplace_conversations WHERE id = %s", (conversation_id,))
                if listing_id:
                    photo = connection.execute("SELECT photo_file, photo_files FROM marketplace_listings WHERE id = %s", (listing_id,)).fetchone()
                    if photo:
                        for filename in set(photo["photo_files"] + ([photo["photo_file"]] if photo["photo_file"] else [])):
                            (MEDIA_DIR / filename).unlink(missing_ok=True)
                    connection.execute("DELETE FROM marketplace_listings WHERE id = %s", (listing_id,))
                connection.execute("DELETE FROM marketplace_profiles WHERE user_id IN (%s, %s)", (seller, buyer))


if __name__ == "__main__":
    unittest.main()
