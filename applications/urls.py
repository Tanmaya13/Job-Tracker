from django.urls import path

from applications.views import applications, auth, board, contacts, dashboard, hunt, offers, records, reminders

urlpatterns = [
    path("", dashboard.dashboard, name="dashboard"),
    path("board/", board.board, name="board"),
    path("board/move/", board.board_move, name="board_move"),
    path("applications/", applications.application_list, name="application_list"),
    path("applications/new/", applications.application_create, name="application_create"),
    path("applications/quick-add/", applications.quick_add, name="application_quick_add"),
    path("applications/<int:pk>/", applications.application_detail, name="application_detail"),
    path("applications/<int:pk>/edit/", applications.application_edit, name="application_edit"),
    path("applications/<int:pk>/delete/", applications.application_delete, name="application_delete"),
    path("applications/<int:pk>/status/", applications.application_status, name="application_status"),
    path("applications/<int:pk>/timeline/<int:sc_pk>/", applications.status_change_edit, name="status_change_edit"),
    path("applications/<int:pk>/interviews/new/", records.interview_create, name="interview_create"),
    path("interviews/<int:pk>/edit/", records.interview_edit, name="interview_edit"),
    path("interviews/<int:pk>/delete/", records.interview_delete, name="interview_delete"),
    path("applications/<int:pk>/offer/", records.offer_edit, name="offer_edit"),
    path("applications/<int:pk>/contacts/link/", records.contact_link, name="contact_link"),
    path("applications/<int:pk>/contacts/<int:contact_pk>/unlink/", records.contact_unlink, name="contact_unlink"),
    path("reminders/", reminders.reminder_list, name="reminder_list"),
    path("reminders/new/", reminders.reminder_create, name="reminder_create"),
    path("reminders/<int:pk>/toggle/", reminders.reminder_toggle, name="reminder_toggle"),
    path("contacts/", contacts.contact_list, name="contact_list"),
    path("contacts/new/", contacts.contact_create, name="contact_create"),
    path("contacts/<int:pk>/", contacts.contact_detail, name="contact_detail"),
    path("contacts/<int:pk>/edit/", contacts.contact_edit, name="contact_edit"),
    path("offers/", offers.offer_compare, name="offer_compare"),
    path("settings/", hunt.hunt_settings, name="hunt_settings"),
    path("settings/resumes/", hunt.resume_upload, name="resume_upload"),
    path("accounts/denied/", auth.access_denied, name="access_denied"),
]
