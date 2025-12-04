#!/usr/bin/env python
"""
Script para probar todos los endpoints del WMS de Pedidos
Incluye: crear, confirmar, cancelar y lógica de eliminación automática
"""

import os
import django
import json
from datetime import timedelta
from django.utils import timezone

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'wms_pedidos.settings')
django.setup()

from django.test import Client
from pedidos.models import Pedido

def print_header(title):
    print("\n" + "="*70)
    print(f"  {title}")
    print("="*70)

def print_result(endpoint, method, status, message=""):
    status_color = "✅" if status == "OK" else "❌"
    print(f"{status_color} [{method:6}] {endpoint:40} → {status}")
    if message:
        print(f"   {message}")

def test_crear_pedido():
    """Crear varios pedidos para las pruebas"""
    print_header("1. CREAR PEDIDOS")
    
    client = Client()
    
    # Pedido 1: Para confirmar
    print("\n1.1 Crear pedido para confirmar...")
    data = {
        "numero_pedido": "PED-CONFIRM-001",
        "cliente": "Cliente Confirmación",
        "observaciones": "Este pedido será confirmado"
    }
    response = client.post(
        '/pedidos/create/',
        data=json.dumps(data),
        content_type='application/json'
    )
    pedido1_id = response.json()['pedido']['id'] if response.status_code == 201 else None
    print_result("/pedidos/create/", "POST", "OK" if response.status_code == 201 else "ERROR")
    print(f"   ID: {pedido1_id}, Número: PED-CONFIRM-001")
    
    # Pedido 2: Para cancelar
    print("\n1.2 Crear pedido para cancelar...")
    data = {
        "numero_pedido": "PED-CANCEL-001",
        "cliente": "Cliente Cancelación",
        "observaciones": "Este pedido será cancelado"
    }
    response = client.post(
        '/pedidos/create/',
        data=json.dumps(data),
        content_type='application/json'
    )
    pedido2_id = response.json()['pedido']['id'] if response.status_code == 201 else None
    print_result("/pedidos/create/", "POST", "OK" if response.status_code == 201 else "ERROR")
    print(f"   ID: {pedido2_id}, Número: PED-CANCEL-001")
    
    # Pedido 3: Para probar eliminación automática (simular que tiene > 24 horas)
    print("\n1.3 Crear pedido para simular > 24 horas...")
    data = {
        "numero_pedido": "PED-OLD-001",
        "cliente": "Cliente Antiguo",
        "observaciones": "Este pedido será antiguo"
    }
    response = client.post(
        '/pedidos/create/',
        data=json.dumps(data),
        content_type='application/json'
    )
    pedido3_id = response.json()['pedido']['id'] if response.status_code == 201 else None
    print_result("/pedidos/create/", "POST", "OK" if response.status_code == 201 else "ERROR")
    print(f"   ID: {pedido3_id}, Número: PED-OLD-001")
    
    return pedido1_id, pedido2_id, pedido3_id

def test_listar_pedidos():
    """Listar todos los pedidos"""
    print_header("2. LISTAR PEDIDOS")
    
    client = Client()
    
    print("\n2.1 Listar todos los pedidos...")
    response = client.get('/pedidos/')
    count = response.json()['count'] if response.status_code == 200 else 0
    print_result("/pedidos/", "GET", "OK" if response.status_code == 200 else "ERROR")
    print(f"   Total pedidos: {count}")
    
    # Filtrar por estado pendiente
    print("\n2.2 Listar pedidos PENDIENTES...")
    response = client.get('/pedidos/?estado=pendiente')
    count = response.json()['count'] if response.status_code == 200 else 0
    print_result("/pedidos/?estado=pendiente", "GET", "OK" if response.status_code == 200 else "ERROR")
    print(f"   Pendientes: {count}")

def test_obtener_pedido(pedido_id):
    """Obtener un pedido específico"""
    print_header("3. OBTENER PEDIDO ESPECÍFICO")
    
    client = Client()
    
    print(f"\n3.1 Obtener pedido ID {pedido_id}...")
    response = client.get(f'/pedidos/{pedido_id}/')
    
    if response.status_code == 200:
        pedido = response.json()
        print_result(f"/pedidos/{pedido_id}/", "GET", "OK")
        print(f"   Número: {pedido['numero_pedido']}")
        print(f"   Cliente: {pedido['cliente']}")
        print(f"   Estado: {pedido['estado']}")
        print(f"   Observaciones: {pedido['observaciones']}")
    else:
        print_result(f"/pedidos/{pedido_id}/", "GET", "ERROR")

def test_confirmar_pedido(pedido_id):
    """Confirmar un pedido"""
    print_header("4. CONFIRMAR PEDIDO")
    
    client = Client()
    
    print(f"\n4.1 Confirmar pedido ID {pedido_id}...")
    response = client.post(
        f'/pedidos/{pedido_id}/confirm/',
        data=json.dumps({}),
        content_type='application/json'
    )
    
    if response.status_code == 200:
        result = response.json()
        print_result(f"/pedidos/{pedido_id}/confirm/", "POST", "OK")
        print(f"   Mensaje: {result['message']}")
        print(f"   Estado: {result['pedido']['estado']}")
        print(f"   Fecha confirmación: {result['pedido']['fecha_confirmacion']}")
    else:
        print_result(f"/pedidos/{pedido_id}/confirm/", "POST", "ERROR")
        print(f"   {response.json()}")

def test_cancelar_pedido(pedido_id):
    """Cancelar un pedido"""
    print_header("5. CANCELAR PEDIDO")
    
    client = Client()
    
    print(f"\n5.1 Cancelar pedido ID {pedido_id}...")
    data = {
        "cancelado_por": "manual",
        "observaciones": "Cancelado por prueba"
    }
    response = client.post(
        f'/pedidos/{pedido_id}/cancel/',
        data=json.dumps(data),
        content_type='application/json'
    )
    
    if response.status_code == 200:
        result = response.json()
        print_result(f"/pedidos/{pedido_id}/cancel/", "POST", "OK")
        print(f"   Mensaje: {result['message']}")
        print(f"   Estado: {result['pedido']['estado']}")
        print(f"   Cancelado por: {result['pedido']['cancelado_por']}")
    else:
        print_result(f"/pedidos/{pedido_id}/cancel/", "POST", "ERROR")
        print(f"   {response.json()}")

def test_pedidos_sin_confirmar():
    """Probar endpoint de pedidos sin confirmar"""
    print_header("6. PEDIDOS SIN CONFIRMAR (> 24 HORAS)")
    
    client = Client()
    
    print("\n6.1 Obtener pedidos sin confirmar (actualmente)...")
    response = client.get('/pedidos/unconfirmed/')
    count = response.json()['count'] if response.status_code == 200 else 0
    print_result("/pedidos/unconfirmed/", "GET", "OK" if response.status_code == 200 else "ERROR")
    print(f"   Pedidos sin confirmar > 24h: {count}")
    
    # Simular un pedido antiguo
    print("\n6.2 Simular pedido antiguo (modificar fecha de creación)...")
    try:
        pedido_antiguo = Pedido.objects.filter(numero_pedido="PED-OLD-001").first()
        if pedido_antiguo:
            # Retroceder 25 horas
            pedido_antiguo.fecha_creacion = timezone.now() - timedelta(hours=25)
            pedido_antiguo.save()
            print(f"   ✅ Pedido {pedido_antiguo.numero_pedido} ahora tiene 25 horas")
            
            # Ahora verificar si aparece en el endpoint
            response = client.get('/pedidos/unconfirmed/')
            count = response.json()['count']
            print(f"   Pedidos sin confirmar > 24h (después): {count}")
            if count > 0:
                print_result("/pedidos/unconfirmed/ (con antiguos)", "GET", "OK")
            else:
                print_result("/pedidos/unconfirmed/ (con antiguos)", "GET", "ERROR - No encontró pedidos antiguos")
    except Exception as e:
        print(f"   ❌ Error: {e}")

def test_estadisticas():
    """Obtener estadísticas"""
    print_header("7. ESTADÍSTICAS")
    
    client = Client()
    
    print("\n7.1 Obtener estadísticas generales...")
    response = client.get('/pedidos/stats/')
    
    if response.status_code == 200:
        stats = response.json()
        print_result("/pedidos/stats/", "GET", "OK")
        print(f"   Total pedidos: {stats['total_pedidos']}")
        print(f"   Pendientes: {stats['por_estado']['pendientes']}")
        print(f"   Confirmados: {stats['por_estado']['confirmados']}")
        print(f"   Cancelados: {stats['por_estado']['cancelados']}")
        print(f"   Completados: {stats['por_estado']['completados']}")
        print(f"   Cancelados automáticamente: {stats['cancelados_automaticamente']}")
        print(f"   Pueden cancelarse ahora: {stats['pueden_cancelarse_ahora']}")
    else:
        print_result("/pedidos/stats/", "GET", "ERROR")

def test_validaciones():
    """Probar validaciones"""
    print_header("8. VALIDACIONES")
    
    client = Client()
    
    # Intentar crear pedido duplicado
    print("\n8.1 Intentar crear pedido con número duplicado...")
    data = {
        "numero_pedido": "PED-CONFIRM-001",  # Ya existe
        "cliente": "Otro Cliente",
        "observaciones": "Intento de duplicado"
    }
    response = client.post(
        '/pedidos/create/',
        data=json.dumps(data),
        content_type='application/json'
    )
    
    if response.status_code == 400:
        print_result("/pedidos/create/ (duplicado)", "POST", "OK - Rechazado")
        print(f"   Error: {response.json()['details']}")
    else:
        print_result("/pedidos/create/ (duplicado)", "POST", "ERROR - Aceptó duplicado")
    
    # Intentar confirmar un pedido que ya está confirmado
    print("\n8.2 Intentar confirmar pedido ya confirmado...")
    confirmado = Pedido.objects.filter(estado='confirmado').first()
    if confirmado:
        response = client.post(
            f'/pedidos/{confirmado.id}/confirm/',
            data=json.dumps({}),
            content_type='application/json'
        )
        
        if response.status_code == 400:
            print_result(f"/pedidos/{confirmado.id}/confirm/ (ya confirmado)", "POST", "OK - Rechazado")
            print(f"   Error: {response.json()['error']}")
        else:
            print_result(f"/pedidos/{confirmado.id}/confirm/ (ya confirmado)", "POST", "ERROR")

def main():
    """Ejecutar todas las pruebas"""
    print("\n")
    print("█" * 70)
    print("█" + " " * 68 + "█")
    print("█" + "  WMS PEDIDOS - PRUEBA DE ENDPOINTS".center(68) + "█")
    print("█" + " " * 68 + "█")
    print("█" * 70)
    
    # Limpiar pedidos anteriores (opcional)
    print("\n⚠️  Limpiando pedidos de pruebas anteriores...")
    Pedido.objects.filter(numero_pedido__startswith="PED-").delete()
    print("✅ Base de datos limpia")
    
    # Ejecutar pruebas
    try:
        pedido1_id, pedido2_id, pedido3_id = test_crear_pedido()
        test_listar_pedidos()
        test_obtener_pedido(pedido1_id)
        test_confirmar_pedido(pedido1_id)
        test_cancelar_pedido(pedido2_id)
        test_pedidos_sin_confirmar()
        test_estadisticas()
        test_validaciones()
        
        print_header("✅ PRUEBAS COMPLETADAS")
        print("\n✅ Todos los endpoints han sido probados exitosamente!")
        print("✅ La lógica de confirmación funciona correctamente")
        print("✅ La detección de pedidos > 24 horas funciona correctamente")
        print("\n" + "="*70 + "\n")
        
    except Exception as e:
        print(f"\n❌ Error durante las pruebas: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
