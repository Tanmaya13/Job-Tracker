from django.conf import settings
from django.db import models

from jobtracker.base_model import BaseModel


class Invite(BaseModel):
    """An email address that may sign up. No token and no expiry: revoking deletes the row."""
    email = models.EmailField(unique=True)
    invited_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="+")

    class Meta:
        ordering = ["email"]

    def save(self, *args, **kwargs):
        # Stored stripped and lower-cased (same rule as services.normalise_email), so
        # " Friend@Example.com " and "friend@example.com" are one invite.
        self.email = self.email.strip().lower()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.email
