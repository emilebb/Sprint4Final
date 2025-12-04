from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.utils import timezone
from django.shortcuts import render
from django.http import JsonResponse
from datetime import timedelta
from .models import Pedido
from .serializers import (
    PedidoSerializer, 
    PedidoCreateSerializer, 
    PedidoCancelSerializer
)

def crear_pedido_html(request):
    return render(request, "pedidos/crear_pedido.html")

def health_check(request):
    """
    Endpoint de salud del microservicio
    GET /health/
    """
    return JsonResponse({
        'status': 'ok',
        'service': 'wms-pedidos-microservice',
        'timestamp': timezone.now().isoformat()
    })


@api_view(['POST'])
def crear_pedido(request):
    """
    Crear un nuevo pedido
    POST /pedidos/create/
    Body: {
        "numero_pedido": "PED-001",
        "cliente": "Juan Pérez",
        "observaciones": "Entrega urgente"
    }
    """
    serializer = PedidoCreateSerializer(data=request.data)
    
    if serializer.is_valid():
        pedido = serializer.save()
        response_serializer = PedidoSerializer(pedido)
        
        return Response({
            'message': 'Pedido creado exitosamente',
            'pedido': response_serializer.data
        }, status=status.HTTP_201_CREATED)
    
    return Response({
        'error': 'Datos inválidos',
        'details': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
def listar_pedidos(request):
    """
    Listar todos los pedidos
    GET /pedidos/
    Query params opcionales:
    - estado: filtrar por estado (pendiente, confirmado, cancelado)
    """
    estado = request.GET.get('estado', None)
    
    if estado:
        pedidos = Pedido.objects.filter(estado=estado)
    else:
        pedidos = Pedido.objects.all()
    
    serializer = PedidoSerializer(pedidos, many=True)
    
    return Response({
        'count': pedidos.count(),
        'pedidos': serializer.data
    })


@api_view(['GET'])
def obtener_pedido(request, pedido_id):
    """
    Obtener un pedido específico
    GET /pedidos/<id>/
    """
    try:
        pedido = Pedido.objects.get(id=pedido_id)
        serializer = PedidoSerializer(pedido)
        
        return Response(serializer.data)
    
    except Pedido.DoesNotExist:
        return Response({
            'error': 'Pedido no encontrado'
        }, status=status.HTTP_404_NOT_FOUND)


@api_view(['POST'])
def confirmar_pedido(request, pedido_id):
    """
    Confirmar un pedido
    POST /pedidos/<id>/confirm/
    """
    try:
        pedido = Pedido.objects.get(id=pedido_id)
        
        if pedido.estado != 'pendiente':
            return Response({
                'error': f'No se puede confirmar un pedido en estado {pedido.estado}'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        pedido.estado = 'confirmado'
        pedido.fecha_confirmacion = timezone.now()
        pedido.save()
        
        serializer = PedidoSerializer(pedido)
        
        return Response({
            'message': 'Pedido confirmado exitosamente',
            'pedido': serializer.data
        })
    
    except Pedido.DoesNotExist:
        return Response({
            'error': 'Pedido no encontrado'
        }, status=status.HTTP_404_NOT_FOUND)


@api_view(['GET'])
def pedidos_sin_confirmar(request):
    """
    Obtener pedidos sin confirmar que tienen más de 24 horas
    GET /pedidos/unconfirmed/
    
    Este endpoint es usado por la función Lambda
    """
    # Calcular el límite de tiempo (hace 24 horas)
    limite_tiempo = timezone.now() - timedelta(hours=24)
    
    # Filtrar pedidos pendientes con más de 24 horas
    pedidos = Pedido.objects.filter(
        estado='pendiente',
        fecha_creacion__lt=limite_tiempo
    )
    
    serializer = PedidoSerializer(pedidos, many=True)
    
    return Response({
        'count': pedidos.count(),
        'pedidos': serializer.data,
        'limite_horas': 24,
        'fecha_limite': limite_tiempo
    })


@api_view(['POST'])
def cancelar_pedido(request, pedido_id):
    """
    Cancelar un pedido específico
    POST /pedidos/<id>/cancel/
    Body: {
        "cancelado_por": "manual" | "automatico",
        "observaciones": "Motivo de cancelación"
    }
    """
    try:
        pedido = Pedido.objects.get(id=pedido_id)
        
        if pedido.estado == 'cancelado':
            return Response({
                'error': 'El pedido ya está cancelado'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if pedido.estado == 'completado':
            return Response({
                'error': 'No se puede cancelar un pedido completado'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Validar datos de cancelación
        serializer = PedidoCancelSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response({
                'error': 'Datos inválidos',
                'details': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Cancelar el pedido
        pedido.estado = 'cancelado'
        pedido.fecha_cancelacion = timezone.now()
        pedido.cancelado_por = serializer.validated_data.get('cancelado_por', 'manual')
        
        # Agregar observaciones si existen
        nueva_observacion = serializer.validated_data.get('observaciones', '')
        if nueva_observacion:
            pedido.observaciones += f"\n[CANCELACIÓN] {nueva_observacion}"
        
        pedido.save()
        
        response_serializer = PedidoSerializer(pedido)
        
        return Response({
            'message': 'Pedido cancelado exitosamente',
            'pedido': response_serializer.data
        })
    
    except Pedido.DoesNotExist:
        return Response({
            'error': 'Pedido no encontrado'
        }, status=status.HTTP_404_NOT_FOUND)


@api_view(['GET'])
def estadisticas(request):
    """
    Obtener estadísticas generales de pedidos
    GET /pedidos/stats/
    """
    total_pedidos = Pedido.objects.count()
    pendientes = Pedido.objects.filter(estado='pendiente').count()
    confirmados = Pedido.objects.filter(estado='confirmado').count()
    cancelados = Pedido.objects.filter(estado='cancelado').count()
    completados = Pedido.objects.filter(estado='completado').count()
    
    # Pedidos cancelados automáticamente
    cancelados_auto = Pedido.objects.filter(
        estado='cancelado',
        cancelado_por='automatico'
    ).count()
    
    # Pedidos que pueden cancelarse ahora
    limite_tiempo = timezone.now() - timedelta(hours=24)
    pueden_cancelarse = Pedido.objects.filter(
        estado='pendiente',
        fecha_creacion__lt=limite_tiempo
    ).count()
    
    return Response({
        'total_pedidos': total_pedidos,
        'por_estado': {
            'pendientes': pendientes,
            'confirmados': confirmados,
            'cancelados': cancelados,
            'completados': completados,
        },
        'cancelados_automaticamente': cancelados_auto,
        'pueden_cancelarse_ahora': pueden_cancelarse,
    })
