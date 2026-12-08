import unittest
from unittest.mock import Mock, patch
from uuid import UUID

from fastapi import HTTPException

from server.auth import current_user
from server.main import current_version, filters


class FilterTests(unittest.TestCase):
    def test_missing_private_dataset_has_empty_version(self):
        connection = Mock()
        connection.execute.return_value.fetchone.return_value = None
        self.assertIsNone(current_version(connection)["version"])

    def test_filters_use_parameters_and_literal_search(self):
        where, params = filters("Fortuner%", "Toyota", None, 2015, 2020, None, None, ["aircon_cold"])
        self.assertIn("tag_ids @> %s::jsonb", where)
        self.assertEqual(params[:3], [r"%Fortuner\%%"] * 3)
        self.assertEqual(params[-1], '["aircon_cold"]')
        self.assertNotIn("Toyota", where)

    def test_inverted_bounds_are_rejected(self):
        with self.assertRaises(HTTPException):
            filters(None, None, None, 2020, 2015, None, None, None)

    def test_tag_count_is_bounded_for_all_filtered_endpoints(self):
        with self.assertRaises(HTTPException) as result:
            filters(None, None, None, None, None, None, None, ["tag"] * 11)
        self.assertEqual(result.exception.status_code, 422)


class AuthTests(unittest.TestCase):
    def test_missing_token_is_rejected(self):
        with self.assertRaises(HTTPException) as result:
            current_user(None)
        self.assertEqual(result.exception.status_code, 401)

    @patch.dict("os.environ", {"SUPABASE_URL": "https://example.supabase.co", "SUPABASE_PUBLISHABLE_KEY": "sb_publishable_test"})
    @patch("server.auth.httpx.get")
    def test_supabase_user_is_verified(self, get):
        get.return_value = Mock(status_code=200)
        get.return_value.json.return_value = {"id": "40f1db5f-59ae-4c8f-8c50-e0e0f773e9ae"}
        self.assertEqual(current_user("Bearer token"), UUID("40f1db5f-59ae-4c8f-8c50-e0e0f773e9ae"))
        self.assertEqual(get.call_args.kwargs["headers"]["Authorization"], "Bearer token")

    @patch.dict("os.environ", {"SUPABASE_URL": "https://example.supabase.co", "SUPABASE_PUBLISHABLE_KEY": "sb_publishable_test"})
    @patch("server.auth.httpx.get")
    def test_invalid_and_unavailable_auth(self, get):
        for status, expected in ((401, 401), (503, 503)):
            get.return_value = Mock(status_code=status)
            with self.subTest(status=status), self.assertRaises(HTTPException) as result:
                current_user("Bearer token")
            self.assertEqual(result.exception.status_code, expected)


if __name__ == "__main__":
    unittest.main()
