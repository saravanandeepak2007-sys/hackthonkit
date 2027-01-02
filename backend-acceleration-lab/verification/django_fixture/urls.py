from rest_framework import routers, serializers, viewsets
from .models import Task


class TaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = ["id", "name", "done"]
        read_only_fields = ["id"]


class TaskViewSet(viewsets.ModelViewSet):
    queryset = Task.objects.all().order_by("id")
    serializer_class = TaskSerializer


router = routers.SimpleRouter()
router.register("tasks", TaskViewSet)
urlpatterns = router.urls
