from django.urls import path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.permissions import AllowAny

from . import views
from . import esquemas  # noqa: F401

urlpatterns = [
    path('salud/', views.SaludView.as_view(), name='salud'),
    path(
        'repuestos/schema/',
        SpectacularAPIView.as_view(
            authentication_classes=[], permission_classes=[AllowAny]
        ),
        name='schema-inventario',
    ),
    path(
        'repuestos/docs/',
        SpectacularSwaggerView.as_view(
            url_name='schema-inventario',
            authentication_classes=[],
            permission_classes=[AllowAny],
        ),
        name='docs-inventario',
    ),
    path('repuestos/', views.RepuestosView.as_view(), name='repuestos'),
    path(
        'repuestos/<int:repuesto_id>/',
        views.RepuestoDetalleView.as_view(),
        name='repuesto-detalle',
    ),
    path(
        'repuestos/<int:repuesto_id>/ingreso/',
        views.RepuestoIngresoView.as_view(),
        name='repuesto-ingreso',
    ),
    path(
        'interno/repuestos/',
        views.RepuestosInternosView.as_view(),
        name='interno-repuestos',
    ),
    path(
        'interno/repuestos/<int:repuesto_id>/',
        views.RepuestoInternoView.as_view(),
        name='interno-repuesto',
    ),
    path(
        'interno/stock/reservar/',
        views.ReservarStockView.as_view(),
        name='interno-stock-reservar',
    ),
    path(
        'interno/stock/devolver/',
        views.DevolverStockView.as_view(),
        name='interno-stock-devolver',
    ),
    path(
        'interno/stock/merma/',
        views.MermaStockView.as_view(),
        name='interno-stock-merma',
    ),
    path(
        'interno/stock/bajo/',
        views.StockBajoView.as_view(),
        name='interno-stock-bajo',
    ),
]
