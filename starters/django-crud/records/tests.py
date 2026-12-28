import secrets

from django.contrib.auth.models import Permission, User
from django.test import Client, TestCase

from .models import Item


class BackendTests(TestCase):
    def setUp(self):
        self.password = secrets.token_urlsafe(20)
        self.alice = User.objects.create_user("alice", password=self.password, is_staff=True)
        self.bob = User.objects.create_user("bob", password=self.password, is_staff=True)
        permissions = Permission.objects.filter(content_type__app_label="records")
        self.alice.user_permissions.set(permissions)
        self.bob.user_permissions.set(permissions)
        self.item = Item.objects.create(title="Synthetic fixture", owner=self.alice)

    def test_health(self):
        self.assertEqual(self.client.get("/health").json(), {"status": "ok"})

    def test_auth_and_ownership(self):
        self.assertEqual(self.client.get("/api/v1/items").status_code, 401)
        self.assertTrue(self.client.login(username="alice", password=self.password))
        self.assertEqual(len(self.client.get("/api/v1/items").json()), 1)
        self.client.force_login(self.bob)
        self.assertEqual(self.client.get("/api/v1/items").json(), [])
        response = self.client.get(f"/admin/records/item/{self.item.pk}/change/")
        self.assertNotContains(response, "Synthetic fixture", status_code=302)

    def test_permission_denied(self):
        user = User.objects.create_user("viewer", password=self.password)
        self.client.force_login(user)
        self.assertEqual(self.client.get("/api/v1/items").status_code, 403)

    def test_admin_crud(self):
        self.client.force_login(self.alice)
        response = self.client.post(
            "/admin/records/item/add/", {"title": "Created in admin", "_save": "Save"}
        )
        self.assertEqual(response.status_code, 302)
        item = Item.objects.get(title="Created in admin")
        self.assertEqual(item.owner, self.alice)
        self.client.post(
            f"/admin/records/item/{item.pk}/change/",
            {"title": "Updated", "completed": "on", "_save": "Save"},
        )
        item.refresh_from_db()
        self.assertEqual(item.title, "Updated")
        self.client.post(f"/admin/records/item/{item.pk}/delete/", {"post": "yes"})
        self.assertFalse(Item.objects.filter(pk=item.pk).exists())

    def test_csrf_protected(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.alice)
        self.assertEqual(
            client.post("/admin/records/item/add/", {"title": "Blocked"}).status_code, 403
        )
