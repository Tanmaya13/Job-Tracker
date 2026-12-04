from django.urls import path

from applications.views.application import (ApplicationCreateApi, ApplicationDetailApi, ApplicationFilterApi,
                                            ApplicationStatusApi, BoardApi, StatusChangeApi)
from applications.views.company import CompanyCreateApi, CompanyDetailApi, CompanyFilterApi
from applications.views.contact import ApplicationContactApi, ContactCreateApi, ContactDetailApi, ContactFilterApi
from applications.views.dashboard import DashboardApi
from applications.views.hunt import HuntSettingsDetailApi
from applications.views.interview import InterviewCreateApi, InterviewDetailApi
from applications.views.offer import OfferCompareApi, OfferCreateApi, OfferDetailApi
from applications.views.reminder import ReminderCreateApi, ReminderDetailApi, ReminderFilterApi
from applications.views.resume import ResumeCreateApi, ResumeDetailApi, ResumeDownloadApi, ResumeFilterApi
from applications.views.search import SearchApi

urlpatterns = [
    path('application/list', ApplicationFilterApi.as_view(), name='application_filter'),
    path('application', ApplicationCreateApi.as_view(), name='application_create'),
    path('application/<int:pk>', ApplicationDetailApi.as_view(), name='application_detail'),
    path('application/<int:pk>/status', ApplicationStatusApi.as_view(), name='application_status'),
    path('application/<int:pk>/contact/<int:contact_pk>', ApplicationContactApi.as_view(), name='application_contact'),
    path('status-change/<int:pk>', StatusChangeApi.as_view(), name='status_change_detail'),
    path('board', BoardApi.as_view(), name='board'),
    path('company/list', CompanyFilterApi.as_view(), name='company_filter'),
    path('company', CompanyCreateApi.as_view(), name='company_create'),
    path('company/<int:pk>', CompanyDetailApi.as_view(), name='company_detail'),
    path('contact/list', ContactFilterApi.as_view(), name='contact_filter'),
    path('contact', ContactCreateApi.as_view(), name='contact_create'),
    path('contact/<int:pk>', ContactDetailApi.as_view(), name='contact_detail'),
    path('reminder/list', ReminderFilterApi.as_view(), name='reminder_filter'),
    path('reminder', ReminderCreateApi.as_view(), name='reminder_create'),
    path('reminder/<int:pk>', ReminderDetailApi.as_view(), name='reminder_detail'),
    path('interview', InterviewCreateApi.as_view(), name='interview_create'),
    path('interview/<int:pk>', InterviewDetailApi.as_view(), name='interview_detail'),
    path('offer/compare', OfferCompareApi.as_view(), name='offer_compare'),
    path('offer', OfferCreateApi.as_view(), name='offer_create'),
    path('offer/<int:pk>', OfferDetailApi.as_view(), name='offer_detail'),
    path('hunt-settings', HuntSettingsDetailApi.as_view(), name='hunt_settings_detail'),
    path('resume/list', ResumeFilterApi.as_view(), name='resume_filter'),
    path('resume', ResumeCreateApi.as_view(), name='resume_create'),
    path('resume/<int:pk>', ResumeDetailApi.as_view(), name='resume_detail'),
    path('resume/<int:pk>/download', ResumeDownloadApi.as_view(), name='resume_download'),
    path('dashboard', DashboardApi.as_view(), name='dashboard'),
    path('search', SearchApi.as_view(), name='search'),
]
