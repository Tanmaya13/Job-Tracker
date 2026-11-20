from django.contrib import admin

from . import models

for model in (
    models.HuntSettings, models.Company, models.Resume, models.Contact,
    models.Application, models.StatusChange, models.Interview,
    models.Reminder, models.Offer,
):
    admin.site.register(model)
