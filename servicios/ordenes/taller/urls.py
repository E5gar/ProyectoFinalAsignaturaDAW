from django.urls import path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.permissions import AllowAny

from . import views
from . import esquemas  # noqa: F401

urlpatterns = [
    path('salud/', views.SaludView.as_view(), name='salud'),
    path(
        'schema/',
        SpectacularAPIView.as_view(
            authentication_classes=[], permission_classes=[AllowAny]
        ),
        name='schema-ordenes',
    ),
    path(
        'docs/',
        SpectacularSwaggerView.as_view(
            url_name='schema-ordenes',
            authentication_classes=[],
            permission_classes=[AllowAny],
        ),
        name='docs-ordenes',
    ),
    path('vehiculos/<str:placa>/', views.VehiculoView.as_view(), name='vehiculo'),
    path(
        'vehiculos/<str:placa>/historial/',
        views.VehiculoHistorialView.as_view(),
        name='vehiculo-historial',
    ),
    path(
        'vehiculos/<int:vehiculo_id>/corregir-placa/',
        views.CorregirPlacaView.as_view(),
        name='vehiculo-corregir-placa',
    ),
    path('ordenes/', views.OrdenesView.as_view(), name='ordenes'),
    path(
        'ordenes/<int:orden_id>/',
        views.OrdenDetalleView.as_view(),
        name='orden-detalle',
    ),
    path(
        'ordenes/<int:orden_id>/estado/',
        views.OrdenEstadoView.as_view(),
        name='orden-estado',
    ),
    path(
        'ordenes/<int:orden_id>/repuestos/',
        views.OrdenRepuestosView.as_view(),
        name='orden-repuestos',
    ),
    path(
        'ordenes/<int:orden_id>/repuestos/<int:item_id>/',
        views.OrdenRepuestoItemView.as_view(),
        name='orden-repuesto-item',
    ),
    path(
        'ordenes/<int:orden_id>/mano-obra/',
        views.OrdenManoObraView.as_view(),
        name='orden-mano-obra',
    ),
    path(
        'ordenes/<int:orden_id>/mano-obra/<int:item_id>/',
        views.OrdenManoObraItemView.as_view(),
        name='orden-mano-obra-item',
    ),
    path(
        'ordenes/<int:orden_id>/presupuesto/enviar/',
        views.EnviarPresupuestoView.as_view(),
        name='orden-presupuesto-enviar',
    ),
    path(
        'ordenes/<int:orden_id>/reservar/',
        views.ReservarOrdenView.as_view(),
        name='orden-reservar',
    ),
    path(
        'ordenes/<int:orden_id>/entregar/',
        views.EntregarOrdenView.as_view(),
        name='orden-entregar',
    ),
    path(
        'ordenes/<int:orden_id>/anular/',
        views.AnularOrdenView.as_view(),
        name='orden-anular',
    ),
    path(
        'ordenes/<int:orden_id>/historial/',
        views.OrdenHistorialView.as_view(),
        name='orden-historial',
    ),
    path(
        'ordenes/<int:orden_id>/repuestos/<int:item_id>/devolver/',
        views.DevolverRepuestoView.as_view(),
        name='orden-repuesto-devolver',
    ),
    path(
        'ordenes/<int:orden_id>/repuestos/<int:item_id>/merma/',
        views.MermaRepuestoView.as_view(),
        name='orden-repuesto-merma',
    ),
    path(
        'ordenes/<int:orden_id>/revertir/',
        views.RevertirOrdenView.as_view(),
        name='orden-revertir',
    ),
    path(
        'publico/seguimiento/<str:token>/',
        views.SeguimientoView.as_view(),
        name='seguimiento',
    ),
    path(
        'publico/seguimiento/<str:token>/decision/',
        views.SeguimientoDecisionView.as_view(),
        name='seguimiento-decision',
    ),
    path('indicadores/', views.IndicadoresView.as_view(), name='indicadores'),
    path('alertas/', views.AlertasView.as_view(), name='alertas'),
    path('mecanicos/', views.MecanicosView.as_view(), name='mecanicos'),
    path(
        'mecanicos/<int:mecanico_id>/',
        views.MecanicoDetalleView.as_view(),
        name='mecanico-detalle',
    ),
    path('bahias/', views.BahiasView.as_view(), name='bahias'),
    path(
        'bahias/<int:bahia_id>/',
        views.BahiaDetalleView.as_view(),
        name='bahia-detalle',
    ),
    path('servicios/', views.ServiciosView.as_view(), name='servicios'),
    path(
        'servicios/<int:servicio_id>/',
        views.ServicioDetalleView.as_view(),
        name='servicio-detalle',
    ),
]
