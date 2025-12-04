from django.db import models
from django.utils import timezone


class Pedido(models.Model):
    """
    Modelo de Pedido para el sistema WMS
    """
    
    # Opciones de estado
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('confirmado', 'Confirmado'),
        ('cancelado', 'Cancelado'),
        ('completado', 'Completado'),
    ]
    
    # Opciones de cancelación
    CANCELADO_POR_CHOICES = [
        ('manual', 'Manual'),
        ('automatico', 'Automático'),
    ]
    
    # Campos principales
    numero_pedido = models.CharField(
        max_length=20, 
        unique=True, 
        help_text="Número único del pedido"
    )
    
    cliente = models.CharField(
        max_length=200,
        help_text="Nombre del cliente"
    )
    
    estado = models.CharField(
        max_length=20,
        choices=ESTADO_CHOICES,
        default='pendiente',
        help_text="Estado actual del pedido"
    )
    
    # Campos de fecha
    fecha_creacion = models.DateTimeField(
        default=timezone.now,
        help_text="Fecha y hora de creación del pedido"
    )
    
    fecha_confirmacion = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Fecha y hora de confirmación del pedido"
    )
    
    fecha_cancelacion = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Fecha y hora de cancelación del pedido"
    )
    
    # Campos adicionales
    cancelado_por = models.CharField(
        max_length=20,
        choices=CANCELADO_POR_CHOICES,
        null=True,
        blank=True,
        help_text="Indica si fue cancelado manual o automáticamente"
    )
    
    observaciones = models.TextField(
        blank=True,
        default='',
        help_text="Observaciones del pedido"
    )
    
    class Meta:
        verbose_name = "Pedido"
        verbose_name_plural = "Pedidos"
        ordering = ['-fecha_creacion']
    
    def __str__(self):
        return f"Pedido {self.numero_pedido} - {self.estado}"
    
    def horas_desde_creacion(self):
        """
        Calcula las horas transcurridas desde la creación
        """
        delta = timezone.now() - self.fecha_creacion
        return delta.total_seconds() / 3600  # Convertir a horas
    
    def puede_cancelarse_automaticamente(self):
        """
        Verifica si el pedido puede cancelarse automáticamente
        """
        return (
            self.estado == 'pendiente' and 
            self.horas_desde_creacion() > 24
        )
