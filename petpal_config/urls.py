from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('', include('accounts.urls')),
    path('', include('pets.urls')),
    path('', include('doctors.urls')),
    path('', include('bookings.urls')),
    path('', include('store.urls')),
    path('dj-admin/', admin.site.urls),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
