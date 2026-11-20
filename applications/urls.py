from django.urls import path

from applications.views import applications, auth, board, dashboard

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
    path("accounts/denied/", auth.access_denied, name="access_denied"),
]
