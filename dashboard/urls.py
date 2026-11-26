from django.urls import path
from . import views

# Uma rota para cada aba do painel
urlpatterns = [
    path("", views.index, name="index"),                 # Visão Geral
    path("acidentes/", views.acidentes, name="acidentes"),
    path("mortes/", views.mortes, name="mortes"),
    path("feridos/", views.feridos, name="feridos"),
    path("rodovias/", views.rodovias, name="rodovias"),
]
