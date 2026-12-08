"""Check that seller photos survive without a writable server filesystem."""

import json
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from fastapi import UploadFile
from PIL import Image

from server.marketplace import listing_photo, replace_listing_photos


class Connection:
    def __init__(self, listing_id):
        self.listing_id = listing_id
        self.listing = {"photo_file": None, "photo_files": []}
        self.blobs = {}
        self.result = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def execute(self, query, params):
        if query.startswith("SELECT photo_file, photo_files"):
            self.result = self.listing
        elif query.startswith("INSERT INTO marketplace_photo_blobs"):
            self.blobs[params[0]] = params[1]
        elif query.startswith("UPDATE marketplace_listings"):
            self.listing = {"photo_file": params[0], "photo_files": json.loads(params[1])}
            self.result = {"id": self.listing_id}
        elif query.startswith("DELETE FROM marketplace_photo_blobs"):
            self.blobs.pop(params[0], None)
        elif query.startswith("SELECT content FROM marketplace_photo_blobs"):
            self.result = {"content": self.blobs[params[0]]} if params[0] in self.blobs else None
        else:
            raise AssertionError(query)
        return self

    def fetchone(self):
        return self.result


class PhotoStorageTests(unittest.TestCase):
    def test_upload_replacement_and_read_are_database_backed(self):
        listing_id = seller_id = uuid4()
        connection = Connection(listing_id)
        picture = BytesIO()
        Image.new("RGB", (32, 24), "#154b72").save(picture, format="PNG")
        upload = lambda: UploadFile(file=BytesIO(picture.getvalue()), filename="car.png")
        folder = Path(__file__).resolve().parents[1] / "tmp" / f"photo-storage-{uuid4()}"
        with patch("server.marketplace.connect", return_value=connection), \
             patch("server.marketplace.require_role"), \
             patch("server.marketplace.MEDIA_DIR", folder):
            self.assertEqual(replace_listing_photos(listing_id, [upload()], seller_id)["data"]["photo_count"], 1)
            first_name = connection.listing["photo_file"]
            self.assertEqual(listing_photo(listing_id, 0).media_type, "image/jpeg")
            self.assertTrue(listing_photo(listing_id, 0).body.startswith(b"\xff\xd8"))
            replace_listing_photos(listing_id, [upload()], seller_id)
            self.assertNotIn(first_name, connection.blobs)
            self.assertEqual(len(connection.blobs), 1)
            self.assertFalse(folder.exists())
