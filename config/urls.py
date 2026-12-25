"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
import os

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from users.views import CustomTokenObtainPairView

urlpatterns = [
    # Set DJANGO_ADMIN_PATH (e.g. "manage-7f3k/") to move the admin login off the guessable /admin/
    path(os.environ.get('DJANGO_ADMIN_PATH', 'admin/'), admin.site.urls),
    path('api/users/', include('users.urls')),
    path('api/articles/', include('articles.urls')),
    path('api/programmes/', include('programmes.urls')),
    path('api/collegium/', include('collegium.urls')),
    path('api/applications/', include('applications.urls')),
    path('api/testimonials/', include('testimonials.urls')),
    path('api/calendar/', include('calendar_app.urls')),
    path('api/contact/', include('contact.urls')),
    path('api/token/', CustomTokenObtainPairView.as_view(), name='login'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='login-refresh'),
    path('api/opportunities/', include('opportunities.urls')),
    path('api/observatory/', include('observatory.urls')),
    path('api/impact/', include('impact.urls')),
    path('api/team/', include('team.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)