"""Same-origin session dashboard. Mount only in generated Django projects."""

import hashlib
import json

from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.core.exceptions import RequestDataTooBig
from django.db import transaction
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.urls import path
from django.utils.http import parse_etags
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from .models import Item


def error(message, code):
    return JsonResponse({"detail": message}, status=code)


def version(data):
    body = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    return '"' + hashlib.sha256(body).hexdigest() + '"'


def fields(request):
    if request.content_type != "application/json":
        raise ValueError
    if int(request.META.get("CONTENT_LENGTH") or 0) > 4096 or len(request.body) > 4096:
        raise ValueError

    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError
        return result

    data = json.loads(request.body.decode("utf-8"), object_pairs_hook=unique)
    if not isinstance(data, dict) or set(data) != {"title", "completed"}:
        raise ValueError
    if not isinstance(data["title"], str) or type(data["completed"]) is not bool:
        raise ValueError
    if len(data["title"]) > 120:
        raise ValueError
    title = data["title"].strip()
    if not title or "\x00" in title:
        raise ValueError
    title.encode("utf-8")
    return {"title": title, "completed": data["completed"]}


@never_cache
@login_required(login_url="/dashboard/login/")
@require_GET
def home(request):
    return render(request, "dashboard/index.html")


@never_cache
@require_GET
def me(request):
    if not request.user.is_authenticated:
        return error("Authentication required", 401)
    return JsonResponse({"username": request.user.get_username()})


@never_cache
@require_http_methods(["GET", "POST", "PUT", "DELETE"])
def items(request, pk=None):
    user = request.user
    if not user.is_authenticated:
        return error("Authentication required", 401)
    method = request.method
    allowed = ("GET", "POST") if pk is None else ("GET", "PUT", "DELETE")
    if method not in allowed:
        response = error("Method not allowed", 405)
        response["Allow"] = ", ".join(allowed)
        return response
    action = {"GET": "view", "POST": "add", "PUT": "change", "DELETE": "delete"}[method]
    if not user.has_perm("records.view_item") or not user.has_perm(f"records.{action}_item"):
        return error("Permission required", 403)
    rows = Item.objects.filter(owner=user)
    if method in {"POST", "PUT"}:
        try:
            values = fields(request)
        except (ValueError, RecursionError, RequestDataTooBig):
            return error("Invalid item", 400)
    if method == "GET" and pk is None:
        values_list = request.GET.getlist("offset") or ["0"]
        raw = values_list[0]
        if len(values_list) != 1 or not raw.isascii() or not raw.isdecimal():
            return error("Invalid offset", 400)
        significant = raw.lstrip("0") or "0"
        if len(significant) > 7 or int(significant) > 1000000:
            return error("Invalid offset", 400)
        offset = int(significant)
        page = list(rows.order_by("id").values("id", "title", "completed")[offset : offset + 51])
        more = len(page) > 50
        page = page[:50]
        response = JsonResponse(page, safe=False)
        response["X-Has-Next"] = "true" if more else "false"
        response["X-Item-ETags"] = json.dumps({r["id"]: version(r) for r in page})
        return response

    if pk is not None:
        if not 1 <= pk <= 2**63 - 1:
            return error("Item not found", 404)
        row = rows.filter(pk=pk)
        condition = request.headers.get("If-Match") if method in {"PUT", "DELETE"} else None
        if condition is not None:
            previous = row.values("id", "title", "completed").first()
            if previous is None:
                return error("Item not found", 404)
            if condition.strip() != "*":
                if version(previous) not in parse_etags(condition):
                    return error("Item changed. Refresh and retry", 412)
                # Repeat the comparison in the UPDATE or DELETE to close the read/write gap.
                row = row.filter(title=previous["title"], completed=previous["completed"])

    with transaction.atomic():
        if method == "POST":
            item = Item.objects.create(owner=user, **values)
        else:
            if method in {"PUT", "DELETE"}:
                changed = row.update(**values) if method == "PUT" else row.delete()[0]
                if not changed:
                    if condition is not None:
                        return error("Item changed. Refresh and retry", 412)
                    return error("Item not found", 404)
                if method == "DELETE":
                    return HttpResponse(status=204)
            item = rows.filter(pk=pk).first()
            if item is None:
                return error("Item not found", 404)
        data = {"id": item.pk, "title": item.title, "completed": item.completed}
        response = JsonResponse(data, status=201 if method == "POST" else 200)
        response["ETag"] = version(data)
        if method == "POST":
            response["X-Item-Offset"] = str((rows.filter(pk__lt=item.pk).count() // 50) * 50)
        return response


urlpatterns = [
    path("", home),
    path(
        "login/", LoginView.as_view(template_name="dashboard/login.html", next_page="/dashboard/")
    ),
    path("logout/", LogoutView.as_view(next_page="/dashboard/login/")),
    path("api/me/", me),
    path("api/items/", items),
    path("api/items/<int:pk>/", items),
]
