from django.contrib import admin
from django.http import HttpResponse
from django.urls import include, path

_FAVICON_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
    '<rect width="24" height="24" rx="6" fill="#0F172A"/>'
    '<path d="M3 12c2.5-4 5-4 7.5 0s5 4 7.5 0 2.5-2 3-2" fill="none" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round"/>'
    '</svg>'
)

urlpatterns = [
    path('favicon.ico', lambda request: HttpResponse(_FAVICON_SVG, content_type='image/svg+xml')),
    path('admin/', admin.site.urls),
    path('', include('accounts.urls')),
    path('teams/', include('teams.urls')),
    path('statuses/', include('statuses.urls')),
    path('', include('notifications.urls')),
]
