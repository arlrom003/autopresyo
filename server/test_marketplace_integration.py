"""Exercise seller ownership and buyer/seller messaging against local PostgreSQL."""

import os
import unittest
from uuid import uuid4

from fastapi.testclient import TestClient

from server.auth import current_user
from server.db import connect, migrate
from server.main import app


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
                "asking_price_centavos": 45000000, "location": "Pampanga",
                "description": "Test car used for the private message integration check.",
            }
            response = client.post("/api/v1/marketplace/listings", json=listing_payload)
            self.assertEqual(response.status_code, 201, response.text)
            listing_id = response.json()["data"]["id"]
            self.assertIn(listing_id, [row["id"] for row in client.get("/api/v1/marketplace/listings").json()["data"]])

            active[0] = buyer
            self.assertEqual(client.post("/api/v1/me/profile", json={"role": "buyer", "display_name": "Test Buyer"}).status_code, 201)
            self.assertEqual(client.post("/api/v1/marketplace/listings", json=listing_payload).status_code, 403)
            response = client.post(f"/api/v1/marketplace/listings/{listing_id}/contact", json={"body": "Is it available?"})
            self.assertEqual(response.status_code, 201, response.text)
            conversation_id = response.json()["data"]["conversation_id"]
            self.assertEqual(len(client.get(f"/api/v1/me/conversations/{conversation_id}/messages").json()["data"]["messages"]), 1)

            active[0] = outsider
            self.assertEqual(client.get(f"/api/v1/me/conversations/{conversation_id}/messages").status_code, 404)
            self.assertEqual(client.post(f"/api/v1/me/conversations/{conversation_id}/messages", json={"body": "Intrusion"}).status_code, 404)

            active[0] = seller
            self.assertEqual(client.post(f"/api/v1/me/conversations/{conversation_id}/messages", json={"body": "Yes, still available."}).status_code, 201)
            active[0] = buyer
            bodies = [row["body"] for row in client.get(f"/api/v1/me/conversations/{conversation_id}/messages").json()["data"]["messages"]]
            self.assertEqual(bodies, ["Is it available?", "Yes, still available."])
        finally:
            app.dependency_overrides.clear()
            with connect() as connection:
                if conversation_id:
                    connection.execute("DELETE FROM marketplace_messages WHERE conversation_id = %s", (conversation_id,))
                    connection.execute("DELETE FROM marketplace_conversations WHERE id = %s", (conversation_id,))
                if listing_id:
                    connection.execute("DELETE FROM marketplace_listings WHERE id = %s", (listing_id,))
                connection.execute("DELETE FROM marketplace_profiles WHERE user_id IN (%s, %s)", (seller, buyer))


if __name__ == "__main__":
    unittest.main()
