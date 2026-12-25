from rest_framework import generics
from rest_framework.permissions import AllowAny

from .models import Application
from .serializers import ApplicationSerializer, ApplicationCreateSerializer
from .permissions import IsAdminOrSuperUserForManagement
from users.throttles import AuthRateThrottle


class ApplicationListCreateView(generics.ListCreateAPIView):
    queryset = Application.objects.all()
    permission_classes = [IsAdminOrSuperUserForManagement]
    throttle_classes = [AuthRateThrottle]

    def get_throttles(self):
        # Only the public submit form is rate-limited; admins listing applications are not
        if self.request.method == 'POST':
            self.throttle_scope = 'application_submit'
            return super().get_throttles()
        return []

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return ApplicationCreateSerializer
        return ApplicationSerializer


class ApplicationDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Admin-only: view, update status, or delete a single application."""
    queryset = Application.objects.all()
    serializer_class = ApplicationSerializer
    permission_classes = [IsAdminOrSuperUserForManagement]