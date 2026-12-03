from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APITestCase

from .models import Gift


class GiftApiTests(APITestCase):
    def payload(self, **changes):
        return {"name": "Книга", "recipient": "Мама", "occasion": "День рождения", "price_kopecks": 150050, "status": "planned", **changes}

    def create(self, **changes):
        response = self.client.post(reverse("gift-list"), self.payload(**changes))
        self.assertEqual(response.status_code, 201, response.data)
        return response.data

    def test_create_and_retrieve_gift(self):
        gift = self.create()
        response = self.client.get(reverse("gift-detail", args=[gift["id"]]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["price_kopecks"], 150050)
        self.assertTrue(response.data["created_at"])

    def test_update_and_delete(self):
        gift = self.create()
        url = reverse("gift-detail", args=[gift["id"]])
        response = self.client.put(url, self.payload(name="Настольная игра", price_kopecks=200000))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["name"], "Настольная игра")
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_required_fields_and_whitespace(self):
        for field in ["name", "recipient", "occasion"]:
            with self.subTest(field=field):
                self.assertEqual(self.client.post(reverse("gift-list"), self.payload(**{field: "  "})).status_code, 400)
                payload = self.payload()
                del payload[field]
                self.assertEqual(self.client.post(reverse("gift-list"), payload).status_code, 400)
        self.assertEqual(Gift.objects.count(), 0)

    def test_field_length_limits(self):
        for field, limit in [("name", 200), ("recipient", 100), ("occasion", 120)]:
            self.assertEqual(self.client.post(reverse("gift-list"), self.payload(**{field: "a" * (limit + 1)})).status_code, 400)

    def test_price_rejects_negative_fraction_boolean_and_string(self):
        for value in [-1, 1.5, True, "100", 1_000_000_001]:
            with self.subTest(value=value):
                self.assertEqual(self.client.post(reverse("gift-list"), self.payload(price_kopecks=value)).status_code, 400)
        self.assertEqual(Gift.objects.count(), 0)

    def test_free_gift_and_default_status(self):
        payload = self.payload(price_kopecks=0)
        del payload["status"]
        response = self.client.post(reverse("gift-list"), payload)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["status"], "planned")

    def test_unknown_status_and_body_field_rejected(self):
        self.assertEqual(self.client.post(reverse("gift-list"), self.payload(status="other")).status_code, 400)
        self.assertEqual(self.client.post(reverse("gift-list"), self.payload(unexpected="x")).status_code, 400)

    def test_patch_status_recalculates_budget(self):
        gift = self.create()
        response = self.client.patch(reverse("gift-detail", args=[gift["id"]]), {"status": "bought"})
        self.assertEqual(response.status_code, 200)
        totals = self.client.get(reverse("summary")).data
        self.assertEqual(totals["remaining_kopecks"], 0)
        self.assertEqual(totals["purchased_kopecks"], 150050)
        self.assertEqual(totals["bought_count"], 1)

    def test_budget_totals_are_exact_in_kopecks(self):
        self.create(price_kopecks=10)
        self.create(price_kopecks=20, status="bought")
        self.create(price_kopecks=30, status="given")
        response = self.client.get(reverse("summary"))
        self.assertEqual(response.data, {"count": 3, "total_kopecks": 60, "remaining_kopecks": 10, "purchased_kopecks": 50, "planned_count": 1, "bought_count": 1, "given_count": 1})

    def test_empty_budget(self):
        self.assertEqual(self.client.get(reverse("summary")).data["total_kopecks"], 0)
        self.assertEqual(self.client.get(reverse("gift-list")).data, [])

    def test_cyrillic_search_and_combined_filters(self):
        wanted = self.create(name="КНИГА", recipient="МАМА", occasion="НОВЫЙ ГОД")
        self.create(name="Игра", recipient="Мама", status="bought")
        self.create(name="Книга", recipient="Друг")
        params = {"search": "книга", "recipient": "мама", "status": "planned"}
        response = self.client.get(reverse("gift-list"), params)
        self.assertEqual([row["id"] for row in response.data], [wanted["id"]])
        self.assertEqual(self.client.get(reverse("summary"), params).data["count"], 1)
        self.assertEqual(len(self.client.get(reverse("gift-list"), {"search": "новый"}).data), 1)

    def test_invalid_query_parameters(self):
        for url in [reverse("gift-list"), reverse("summary")]:
            self.assertEqual(self.client.get(url, {"status": "invalid"}).status_code, 400)
            self.assertEqual(self.client.get(url, {"unknown": "x"}).status_code, 400)

    def test_missing_gift_does_not_change_data(self):
        self.assertEqual(self.client.patch(reverse("gift-detail", args=[999]), {"status": "given"}).status_code, 404)
        self.assertEqual(self.client.delete(reverse("gift-detail", args=[999])).status_code, 404)

    def test_health_and_schema(self):
        self.assertEqual(self.client.get(reverse("health")).data, {"status": "ready"})
        response = self.client.get(reverse("schema"), HTTP_ACCEPT="application/json")
        self.assertEqual(response.status_code, 200)
        self.assertIn("/api/v1/gifts/", response.data["paths"])

    def test_allowed_cors_origin_and_preflight(self):
        origin = "https://soowia.github.io"
        response = self.client.options(reverse("gift-list"), HTTP_ORIGIN=origin, HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST", HTTP_ACCESS_CONTROL_REQUEST_HEADERS="content-type", HTTP_ACCESS_CONTROL_REQUEST_PRIVATE_NETWORK="true")
        self.assertEqual(response["Access-Control-Allow-Origin"], origin)
        self.assertEqual(response["Access-Control-Allow-Private-Network"], "true")
        self.assertNotIn("Access-Control-Allow-Credentials", response)

    def test_unlisted_origin_not_allowed(self):
        response = self.client.get(reverse("gift-list"), HTTP_ORIGIN="https://example.com")
        self.assertNotIn("Access-Control-Allow-Origin", response)

    @override_settings(ALLOWED_HOSTS=["localhost"])
    def test_unknown_host_rejected(self):
        self.assertEqual(self.client.get(reverse("health"), HTTP_HOST="not-allowed.example").status_code, 400)
