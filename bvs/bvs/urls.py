from django.contrib import admin
from django.urls import path, include
from django.conf.urls.static import static
from django.conf import settings

urlpatterns = [
    path('admin/', admin.site.urls),  # Django admin panel
    path('voters/', include('voters.urls')),  # Voter-related URLs
    path('elections/', include('elections.urls')),  # Election-related URLs
    path('admin_panel/', include('admin_panel.urls')),  # Admin panel URLs
    path('biometrics/', include('biometrics.urls')),  # Biometric authentication URLs
]+ static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)