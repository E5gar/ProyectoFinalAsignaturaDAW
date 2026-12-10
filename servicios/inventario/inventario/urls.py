from django.urls import path

from . import views

urlpatterns = [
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
