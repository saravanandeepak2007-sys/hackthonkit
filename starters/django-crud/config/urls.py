from django.contrib import admin
from django.urls import path
from records.views import health, item_list

urlpatterns = [
    path("health", health),
    path("api/v1/items", item_list),
    path("admin/", admin.site.urls),
]
