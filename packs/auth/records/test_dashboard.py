import secrets
from unittest.mock import patch

from django.contrib.auth.models import Permission, User
from django.contrib.sessions.models import Session
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import Client, TestCase

from .models import Item

BASE = "/dashboard/"
ITEMS = BASE + "api/items/"
BODY = {"title": "  Review sensor  ", "completed": False}


class DashboardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.password = secrets.token_urlsafe(24)
        for name in ("alice", "bob"):
            user = User.objects.create_user(name, password=cls.password)
            user.user_permissions.set(Permission.objects.filter(content_type__app_label="records"))

    def login(self, name):
        client = Client(enforce_csrf_checks=True)
        url = BASE + "login/"
        self.assertEqual(client.get(url).status_code, 200)
        old = client.cookies["csrftoken"].value
        data = {"username": name, "password": self.password}
        self.assertEqual(client.post(url, data).status_code, 403)
        self.assertEqual(client.post(url, data, HTTP_X_CSRFTOKEN=old).status_code, 302)
        self.assertNotEqual(client.cookies["csrftoken"].value, old)
        self.assertContains(client.get(BASE), "My work")
        self.assertEqual(client.get(BASE + "api/me/").json(), {"username": name})
        return client

    def send(self, client, method, path, data=BODY):
        return getattr(client, method)(
            path,
            data,
            content_type="application/json",
            HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value,
        )

    def test_isolation_and_crud(self):
        a, b = self.login("alice"), self.login("bob")
        self.assertEqual(a.post(ITEMS, BODY, content_type="application/json").status_code, 403)
        created = self.send(a, "post", ITEMS)
        self.assertEqual(created.status_code, 201)
        url = ITEMS + str(created.json()["id"]) + "/"
        self.assertEqual(created.json()["title"], "Review sensor")
        self.assertEqual(a.get(ITEMS).json(), [created.json()])
        self.assertEqual(b.get(ITEMS).json(), [])
        self.assertEqual(b.get(url).status_code, 404)
        for method in ("put", "delete"):
            self.assertEqual(self.send(b, method, url).status_code, 404)
        self.assertEqual(a.get(url).json(), created.json())
        update = self.send(a, "put", url, {"title": "Done", "completed": True})
        self.assertTrue(update.json()["completed"])
        self.assertEqual(a.get("/api/v1/items").json(), [update.json()])
        self.assertEqual(self.send(a, "post", "/api/v1/items").status_code, 405)
        self.assertEqual(self.send(a, "delete", url).status_code, 204)
        self.assertEqual(a.get(url).status_code, 404)

    def test_validation_permissions_and_pagination(self):
        a = self.login("alice")
        for data in [
            b"{",
            b'{"title":"first","title":"second","completed":true}',
            {**BODY, "title": "x" * 120 + " "},
            b" " * 4097,
            [],
            {},
            {**BODY, "owner_id": 2},
            {**BODY, "title": " "},
            {**BODY, "title": "x" * 121},
            {**BODY, "completed": 1},
        ]:
            self.assertEqual(self.send(a, "post", ITEMS, data).status_code, 400)
        self.assertFalse(Item.objects.exists())
        user = User.objects.get(username="alice")
        Item.objects.bulk_create(Item(owner=user, title=str(i)) for i in range(51))
        self.assertEqual(len(a.get(ITEMS).json()), 50)
        self.assertEqual(a.get(ITEMS + "?offset=50").json()[0]["title"], "50")
        self.assertEqual(a.get(ITEMS + "?offset=-1").status_code, 400)
        user.user_permissions.set(Permission.objects.filter(codename="view_item"))
        self.assertEqual(a.get(ITEMS).status_code, 200)
        for method, path in [("post", ITEMS), ("put", ITEMS + "1/"), ("delete", ITEMS + "1/")]:
            self.assertEqual(self.send(a, method, path).status_code, 403)
        user.user_permissions.clear()
        self.assertEqual(a.get(ITEMS).status_code, 403)

    def test_failed_login_and_method_guards(self):
        client = Client(enforce_csrf_checks=True)
        url = BASE + "login/"
        client.get(url)
        failed = client.post(
            url,
            {"username": "bob", "password": secrets.token_urlsafe(24)},
            HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value,
        )
        self.assertEqual(failed.status_code, 200)
        self.assertEqual(client.get(BASE + "api/me/").status_code, 401)
        a = self.login("alice")
        self.assertEqual(self.send(a, "delete", ITEMS).status_code, 405)
        self.assertEqual(self.send(a, "post", ITEMS + "1/").status_code, 405)
        self.assertEqual(
            a.post(
                ITEMS,
                BODY,
                content_type="application/json",
                HTTP_X_CSRFTOKEN=a.cookies["csrftoken"].value,
                HTTP_ORIGIN="https://untrusted.invalid",
            ).status_code,
            403,
        )

    def test_logout_invalid_and_expired_session(self):
        self.assertEqual(self.client.get(ITEMS).status_code, 401)
        a = self.login("alice")
        self.assertEqual(a.post(BASE + "logout/").status_code, 403)
        self.assertEqual(self.send(a, "post", BASE + "logout/").status_code, 302)
        self.assertEqual(a.get(ITEMS).status_code, 401)
        b = self.login("bob")
        Session.objects.filter(session_key=b.session.session_key).delete()
        self.assertEqual(b.get(BASE + "api/me/").status_code, 401)
        self.assertEqual(b.get(BASE).status_code, 302)

    def test_provisioning_preserves_existing_accounts(self):
        command = "records.management.commands.create_dashboard_user.getpass"
        with patch(command, return_value=self.password):
            call_command("create_dashboard_user", "viewer", "--read-only")
        viewer = User.objects.get(username="viewer")
        self.assertFalse(viewer.is_staff)
        self.assertEqual(viewer.get_all_permissions(), {"records.view_item"})
        with (
            patch(command, return_value=secrets.token_urlsafe(24)),
            self.assertRaises(CommandError),
        ):
            call_command("create_dashboard_user", "viewer")
        viewer.refresh_from_db()
        self.assertTrue(viewer.check_password(self.password))
        self.assertFalse(viewer.user_permissions.filter(codename="change_item").exists())
        with patch(command, side_effect=["one", "two"]), self.assertRaises(CommandError):
            call_command("create_dashboard_user", "invalid")
        self.assertFalse(User.objects.filter(username="invalid").exists())

    def test_exact_offset(self):
        a = self.login("alice")
        for query in ("1_0", "1&offset=0", "%2B1", "%201", "1.0", "1000001"):
            self.assertEqual(a.get(ITEMS + "?offset=" + query).status_code, 400)
        self.assertEqual(a.get(ITEMS + "?offset=1000000").status_code, 200)

    def test_multiline_and_last_page(self):
        a = self.login("alice")
        owner = User.objects.get(username="alice")
        Item.objects.bulk_create(Item(owner=owner, title=str(i)) for i in range(50))
        self.assertEqual(a.get(ITEMS)["X-Has-Next"], "false")
        title = "alpha\nbeta"
        created = self.send(a, "post", ITEMS, {"title": title, "completed": False})
        self.assertEqual(created.json()["title"], title)
        self.assertContains(a.get(BASE), "<textarea")
        self.assertEqual(created["X-Item-Offset"], "50")
        self.assertEqual(a.get(ITEMS)["X-Has-Next"], "true")
        self.assertEqual(a.get(ITEMS + "?offset=50")["X-Has-Next"], "false")
        self.assertEqual(a.get(ITEMS + "?offset=50").json(), [created.json()])

    def test_browser_detects_stale_edits(self):
        import json

        a = self.login("alice")
        created = self.send(a, "post", ITEMS)
        url = ITEMS + str(created.json()["id"]) + "/"
        version = created["ETag"]
        self.assertEqual(a.get(url)["ETag"], version)
        tags = json.loads(a.get(ITEMS)["X-Item-ETags"])
        self.assertEqual(tags[str(created.json()["id"])], version)
        kwargs = {"HTTP_X_CSRFTOKEN": a.cookies["csrftoken"].value, "HTTP_IF_MATCH": version}
        new = a.put(
            url,
            {"title": "second tab", "completed": True},
            content_type="application/json",
            **kwargs,
        )
        self.assertEqual(new.status_code, 200)
        self.assertNotEqual(new["ETag"], version)
        self.assertEqual(
            a.put(url, BODY, content_type="application/json", **kwargs).status_code, 412
        )
        self.assertEqual(a.delete(url, **kwargs).status_code, 412)
        self.assertEqual(a.get(url).json(), new.json())
        kwargs["HTTP_IF_MATCH"] = new["ETag"]
        self.assertEqual(a.delete(url, **kwargs).status_code, 204)
