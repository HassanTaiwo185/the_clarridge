from django.urls import path
from .report_views import ReportExportView, ReportView
from .views import ApplicationListCreateView, ApplicationDetailView

urlpatterns = [
    path("report/", ReportView.as_view(), name="application-report"),
    path("report/export/", ReportExportView.as_view(), name="application-report-export"),
    path('', ApplicationListCreateView.as_view(), name='application-list-create'),
    path('<int:pk>/', ApplicationDetailView.as_view(), name='application-detail'),
]