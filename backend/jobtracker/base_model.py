from django.db import models


class BaseModel(models.Model):
    """Audit columns for every table. User ids are plain numbers so history survives user deletion."""
    created_on = models.DateTimeField(auto_now_add=True)
    created_by = models.PositiveIntegerField(null=True, blank=True)
    modified_on = models.DateTimeField(auto_now=True)
    modified_by = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        abstract = True
