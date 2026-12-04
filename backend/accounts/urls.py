from django.urls import path

from accounts.views import (AccountDeleteApi, AccountExportApi, InviteCreateApi, InviteDetailApi, InviteFilterApi,
                            UserActiveApi, UserFilterApi)

urlpatterns = [
    path('invite/list', InviteFilterApi.as_view(), name='invite_filter'),
    path('invite', InviteCreateApi.as_view(), name='invite_create'),
    path('invite/<int:pk>', InviteDetailApi.as_view(), name='invite_detail'),
    path('user/list', UserFilterApi.as_view(), name='user_filter'),
    path('user/<int:pk>/active', UserActiveApi.as_view(), name='user_active'),
    path('account/export', AccountExportApi.as_view(), name='account_export'),
    path('account/delete', AccountDeleteApi.as_view(), name='account_delete'),
]
