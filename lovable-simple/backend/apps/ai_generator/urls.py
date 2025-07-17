from django.urls import path
from . import views

urlpatterns = [
    path('generate/', views.generate_website, name='generate_website'),
    path('projects/<uuid:project_id>/', views.get_project, name='get_project'),
    path('projects/', views.list_projects, name='list_projects'),
] 