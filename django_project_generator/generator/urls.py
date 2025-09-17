from django.urls import path
from . import views

app_name = 'generator'
urlpatterns = [
    path('', views.index, name='index'),
    path('generate/', views.generate_project, name='generate_project'),
]