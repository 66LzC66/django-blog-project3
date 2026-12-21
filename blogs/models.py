from django.conf import settings
from django.db import models


class BlogPost(models.Model):
    """一篇博文。"""

    title = models.CharField(max_length=160)
    text = models.TextField()
    date_added = models.DateTimeField(auto_now_add=True)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    def __str__(self):
        return self.title
