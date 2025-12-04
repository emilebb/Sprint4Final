from rest_framework import serializers
from .models import Pedido


class PedidoSerializer(serializers.ModelSerializer):
    """
    Serializer completo para el modelo Pedido
    """
    horas_desde_creacion = serializers.SerializerMethodField()
    
    class Meta:
        model = Pedido
        fields = [
            'id',
            'numero_pedido',
            'cliente',
            'estado',
            'fecha_creacion',
            'fecha_confirmacion',
            'fecha_cancelacion',
            'cancelado_por',
            'observaciones',
            'horas_desde_creacion',
        ]
        read_only_fields = ['id', 'fecha_creacion']
    
    def get_horas_desde_creacion(self, obj):
        """
        Calcula horas desde la creación
        """
        return round(obj.horas_desde_creacion(), 2)


class PedidoCreateSerializer(serializers.ModelSerializer):
    """
    Serializer para crear pedidos
    """
    class Meta:
        model = Pedido
        fields = ['numero_pedido', 'cliente', 'observaciones']


class PedidoCancelSerializer(serializers.Serializer):
    """
    Serializer para cancelar pedidos
    """
    cancelado_por = serializers.ChoiceField(
        choices=['manual', 'automatico'],
        default='manual'
    )
    observaciones = serializers.CharField(
        required=False, 
        allow_blank=True,
        default=''
    )