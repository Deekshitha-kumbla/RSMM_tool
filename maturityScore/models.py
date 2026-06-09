from django.db import models
from django.conf import settings
from django.utils import timezone
from django.contrib.auth.models import User




class RepositoryScore(models.Model):
    repo_url = models.URLField()
    repo_name = models.CharField(max_length=255)

    version = models.IntegerField()
    version_name = models.CharField(max_length=50)

    score_data = models.JSONField()
    top_categories = models.JSONField()
    source = models.CharField(
    max_length=20,
    choices=[("auto", "Auto"), ("excel", "User Upload")],
    default="auto"
)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-version']
        unique_together = ('repo_url', 'version')

    def __str__(self):
        return f"{self.repo_name} - v{self.version}"

