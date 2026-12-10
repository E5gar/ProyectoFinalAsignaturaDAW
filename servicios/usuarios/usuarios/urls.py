from django.urls import path

from . import views

urlpatterns = [
    path('auth/login/', views.LoginView.as_view(), name='login'),
    path('interno/verificar/', views.VerificarTokenView.as_view(), name='interno-verificar'),
    path(
        'interno/usuarios/buscar/',
        views.BuscarUsuarioView.as_view(),
        name='interno-usuario-buscar',
    ),
    path(
        'interno/usuarios/<int:usuario_id>/',
        views.UsuarioInternoView.as_view(),
        name='interno-usuario',
    ),
]
