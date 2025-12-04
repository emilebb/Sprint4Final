# Sprint4Final

Sistema de gestión de pedidos WMS (Warehouse Management System)

## Descripción
Este proyecto es un sistema de gestión de pedidos desarrollado en Django que permite administrar pedidos, productos y clientes de manera eficiente.

## Estructura del Proyecto
- `pedidos/` - Aplicación principal de gestión de pedidos
- `wms_pedidos/` - Configuración del proyecto Django
- `test_endpoints.py` - Tests de los endpoints de la API
- `requirements.txt` - Dependencias del proyecto

## Instalación

1. Clona el repositorio:
```bash
git clone https://github.com/emilebb/Sprint4Final.git
cd Sprint4Final
```

2. Crea un entorno virtual:
```bash
python -m venv venv
venv\Scripts\activate  # En Windows
```

3. Instala las dependencias:
```bash
pip install -r requirements.txt
```

4. Ejecuta las migraciones:
```bash
python manage.py migrate
```

5. Inicia el servidor:
```bash
python manage.py runserver
```

## Uso
El sistema estará disponible en `http://localhost:8000`

## Tecnologías Utilizadas
- Django
- SQLite
- Python

## Contribución
Este es un proyecto de Sprint 4 Final.
