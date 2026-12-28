from django.conf import settings
from django.db import models


class Item(models.Model):
    title = models.CharField(max_length=120)
    completed = models.BooleanField(default=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    def __str__(self):
        return self.title
