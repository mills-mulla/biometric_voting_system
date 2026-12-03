from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import redirect

urlpatterns = [
    path('', lambda r: redirect('voting:home'), name='root'),
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls', namespace='accounts')),
    path('elections/', include('elections.urls', namespace='elections')),
    path('voters/', include('voters.urls', namespace='voters')),
    path('vote/', include('voting.urls', namespace='voting')),
    path('audit/', include('audit.urls', namespace='audit')),
    path('api/v1/', include('api.urls', namespace='api')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
