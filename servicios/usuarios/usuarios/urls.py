from django.urls import path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.permissions import AllowAny

from . import views

urlpatterns = [
    path('salud/', views.SaludView.as_view(), name='salud'),
    path('auth/login/', views.LoginView.as_view(), name='login'),
    path(
        'auth/schema/',
        SpectacularAPIView.as_view(
            authentication_classes=[], permission_classes=[AllowAny]
        ),
        name='schema-usuarios',
    ),
    path(
        'auth/docs/',
        SpectacularSwaggerView.as_view(
            url_name='schema-usuarios',
            authentication_classes=[],
            permission_classes=[AllowAny],
        ),
        name='docs-usuarios',
    ),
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
