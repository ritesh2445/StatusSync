from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('accounts.urls')),
    path('teams/', include('teams.urls')),
    path('statuses/', include('statuses.urls')),
    path('', include('notifications.urls')),
]
