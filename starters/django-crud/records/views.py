from django.db import connection
from django.http import JsonResponse
from django.views.decorators.http import require_GET

from .models import Item


@require_GET
def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception:
        return JsonResponse({"detail": "Database unavailable"}, status=503)
    return JsonResponse({"status": "ok"})


@require_GET
def item_list(request):
    if not request.user.is_authenticated:
        return JsonResponse({"detail": "Authentication required"}, status=401)
    if not request.user.has_perm("records.view_item"):
        return JsonResponse({"detail": "Permission required"}, status=403)
    rows = (
        Item.objects.filter(owner=request.user)
        .order_by("id")
        .values("id", "title", "completed")[:100]
    )
    return JsonResponse(list(rows), safe=False)
