from django.urls import path

from applications.views import applications, auth, board, dashboard

urlpatterns = [
    path("", dashboard.dashboard, name="dashboard"),
    path("board/", board.board, name="board"),
    path("board/move/", board.board_move, name="board_move"),
    path("applications/quick-add/", applications.quick_add, name="application_quick_add"),
    path("accounts/denied/", auth.access_denied, name="access_denied"),
]
