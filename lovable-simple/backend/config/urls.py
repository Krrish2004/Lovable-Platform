from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('apps.ai_generator.urls')),
    path('api/', include('apps.file_manager.urls')),
] 