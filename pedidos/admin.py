from django.contrib import admin
from .models import Pedido


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = [
        'numero_pedido', 
        'cliente', 
        'estado', 
        'fecha_creacion',
        'cancelado_por',
    ]
    list_filter = ['estado', 'cancelado_por', 'fecha_creacion']
    search_fields = ['numero_pedido', 'cliente']
    readonly_fields = [
        'fecha_creacion', 
        'fecha_confirmacion', 
        'fecha_cancelacion'
    ]
    
    fieldsets = (
        ('Información General', {
            'fields': ('numero_pedido', 'cliente', 'estado')
        }),
        ('Fechas', {
            'fields': (
                'fecha_creacion', 
                'fecha_confirmacion', 
                'fecha_cancelacion'
            )
        }),
        ('Cancelación', {
            'fields': ('cancelado_por', 'observaciones')
        }),
    )
