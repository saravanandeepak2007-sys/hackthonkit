from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import ensure_csrf_cookie


@ensure_csrf_cookie
def security_probe(request):
    request.session["disposable_probe"] = True
    return JsonResponse({"status": "ok"})


urlpatterns = [path("probe/", security_probe)]
