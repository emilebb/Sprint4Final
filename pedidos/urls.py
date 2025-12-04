from django.urls import path
from . import views

urlpatterns = [
    # Health check
    path('health/', views.health_check, name='health_check'),
    
    # CRUD de pedidos
    path('pedidos/', views.listar_pedidos, name='listar_pedidos'),
    path('pedidos/form/', views.crear_pedido_html, name='crear_pedido_form'),
    path('pedidos/create/', views.crear_pedido, name='crear_pedido'),
    path('pedidos/unconfirmed/', views.pedidos_sin_confirmar, name='pedidos_sin_confirmar'),
    path('pedidos/stats/', views.estadisticas, name='estadisticas'),
    path('pedidos/<int:pedido_id>/', views.obtener_pedido, name='obtener_pedido'),
    
    # Acciones sobre pedidos
    path('pedidos/<int:pedido_id>/confirm/', views.confirmar_pedido, name='confirmar_pedido'),
    path('pedidos/<int:pedido_id>/cancel/', views.cancelar_pedido, name='cancelar_pedido'),
]