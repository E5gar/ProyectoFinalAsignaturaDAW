from django.urls import path

from . import views

urlpatterns = [
    path('auth/login/', views.LoginView.as_view(), name='login'),
    path('vehiculos/<str:placa>/', views.VehiculoView.as_view(), name='vehiculo'),
    path('ordenes/', views.OrdenesView.as_view(), name='ordenes'),
    path(
        'ordenes/<int:orden_id>/',
        views.OrdenDetalleView.as_view(),
        name='orden-detalle',
    ),
]
