# ***************** Universidad de los Andes ***********************
# ****** Departamento de Ingeniería de Sistemas y Computación ******
# ********** Arquitectura y diseño de Software - ISIS2503 **********
#
# Infraestructura para ASR de Microservicio de Pedidos WMS
#
# Elementos a desplegar en AWS:
# 1. Grupos de seguridad:
#    - wms-traffic-apps (puerto 8080)
#    - wms-traffic-db (puerto 5432)
#    - wms-traffic-ssh (puerto 22)
#
# 2. Instancias EC2:
#    - wms-pedidos-db (PostgreSQL instalado y configurado)
#    - wms-pedidos-ms (Servicio de pedidos instalado y configurado)
#
# 3. Función Lambda:
#    - wms-cancel-unconfirmed (Función serverless para cancelación automática)
#
# 4. EventBridge Scheduler:
#    - wms-scheduler (Ejecuta Lambda cada 1 hora)
# ******************************************************************

terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "6.18.0"
    }
  }
}

# Variable. Define la región de AWS donde se desplegará la infraestructura.
variable "region" {
  description = "AWS region for deployment"
  type        = string
  default     = "us-east-1"
}

# Variable. Define el prefijo usado para nombrar los recursos en AWS.
variable "project_prefix" {
  description = "Prefix used for naming AWS resources"
  type        = string
  default     = "wms"
}

# Variable. Define el tipo de instancia EC2 a usar para las máquinas virtuales.
variable "instance_type" {
  description = "EC2 instance type for application hosts"
  type        = string
  default     = "t3.micro"
}

# Variable. Define la URL del repositorio GitHub del microservicio.
variable "github_repo" {
  description = "GitHub repository URL for the microservice"
  type        = string
  default     = "https://github.com/emilebb/Sprint4Final"
}

# Proveedor. Define el proveedor de infraestructura (AWS) y la región.
provider "aws" {
  region = var.region
}

# Variables locales usadas en la configuración de Terraform.
locals {
  project_name = "${var.project_prefix}-pedidos"
  repository   = var.github_repo

  common_tags = {
    Project   = local.project_name
    ManagedBy = "Terraform"
    ASR       = "Modifiability-CancellationRule"
  }
}

# Data Source. Busca la AMI más reciente de Ubuntu 24.04 usando los filtros especificados.
data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"]

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]
  }

  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

# Recurso. Define el grupo de seguridad para el tráfico de los microservicios (8080).
resource "aws_security_group" "traffic_apps" {
  name        = "${var.project_prefix}-traffic-apps"
  description = "Allow application traffic on port 8080"

  ingress {
    description = "HTTP access for service layer"
    from_port   = 8080
    to_port     = 8080
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = merge(local.common_tags, {
    Name = "${var.project_prefix}-traffic-apps"
  })
}

# Recurso. Define el grupo de seguridad para el tráfico de las bases de datos (5432).
resource "aws_security_group" "traffic_db" {
  name        = "${var.project_prefix}-traffic-db"
  description = "Allow PostgreSQL access"

  ingress {
    description = "Traffic from anywhere to DB"
    from_port   = 5432
    to_port     = 5432
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = merge(local.common_tags, {
    Name = "${var.project_prefix}-traffic-db"
  })
}

# Recurso. Define el grupo de seguridad para el tráfico SSH (22) y permite todo el tráfico saliente.
resource "aws_security_group" "traffic_ssh" {
  name        = "${var.project_prefix}-traffic-ssh"
  description = "Allow SSH access"

  ingress {
    description = "SSH access from anywhere"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    description = "Allow all outbound traffic"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = merge(local.common_tags, {
    Name = "${var.project_prefix}-traffic-ssh"
  })
}

# Recurso. Define la instancia EC2 para la base de datos PostgreSQL de pedidos.
# Esta instancia incluye un script de creación para instalar y configurar PostgreSQL usando Docker.
resource "aws_instance" "pedidos_db" {
  ami                         = data.aws_ami.ubuntu.id
  instance_type               = var.instance_type
  associate_public_ip_address = true
  vpc_security_group_ids      = [aws_security_group.traffic_db.id, aws_security_group.traffic_ssh.id]

  user_data = <<-EOT
              #!/bin/bash
              
              # Actualizar sistema
              sudo apt-get update -y
              sudo apt-get install -y docker.io
              sudo systemctl start docker
              sudo systemctl enable docker

              # Crear contenedor PostgreSQL para pedidos
              sudo docker run --restart=always -d \
                -e POSTGRES_USER=pedidos_user \
                -e POSTGRES_DB=pedidos_db \
                -e POSTGRES_PASSWORD=wms2024 \
                -p 5432:5432 \
                --name pedidos-db \
                postgres:16
              EOT

  tags = merge(local.common_tags, {
    Name = "${var.project_prefix}-pedidos-db"
    Role = "pedidos-database"
  })
}

# Recurso. Define la instancia EC2 para el microservicio de Pedidos (Django).
# Esta instancia incluye un script de creación para instalar el microservicio de Pedidos y aplicar las migraciones.
resource "aws_instance" "pedidos_ms" {
  ami                         = data.aws_ami.ubuntu.id
  instance_type               = var.instance_type
  associate_public_ip_address = true
  vpc_security_group_ids      = [aws_security_group.traffic_apps.id, aws_security_group.traffic_ssh.id]

  user_data = <<-EOT
              #!/bin/bash

              # Configurar variables de entorno para la base de datos
              export PEDIDOS_DB_HOST=${aws_instance.pedidos_db.private_ip}
              echo "PEDIDOS_DB_HOST=${aws_instance.pedidos_db.private_ip}" | sudo tee -a /etc/environment

              # Actualizar sistema e instalar dependencias
              sudo apt-get update -y
              sudo apt-get install -y python3-pip git build-essential libpq-dev python3-dev python3-venv

              # Crear directorio de trabajo
              sudo mkdir -p /opt/wms
              cd /opt/wms

              # Clonar repositorio del microservicio
              if [ ! -d wms-pedidos-microservice ]; then
                sudo git clone ${local.repository}
              fi
              
              cd wms-pedidos-microservice

              # Crear entorno virtual y instalar dependencias
              sudo python3 -m venv venv
              sudo ./venv/bin/pip install --upgrade pip
              sudo ./venv/bin/pip install -r requirements.txt

              # Esperar a que la base de datos esté lista
              sleep 30

              # Aplicar migraciones
              sudo ./venv/bin/python manage.py makemigrations
              sudo ./venv/bin/python manage.py migrate

              # Crear superusuario automáticamente (opcional para testing)
              echo "from django.contrib.auth import get_user_model; User = get_user_model(); User.objects.filter(username='admin').exists() or User.objects.create_superuser('admin', 'admin@wms.com', 'admin123')" | sudo ./venv/bin/python manage.py shell

              # Nota: El servidor debe iniciarse manualmente o con un servicio systemd
              # Para iniciar manualmente: sudo /opt/wms/wms-pedidos-microservice/venv/bin/python manage.py runserver 0.0.0.0:8080
              EOT

  tags = merge(local.common_tags, {
    Name = "${var.project_prefix}-pedidos-ms"
    Role = "pedidos-microservice"
  })

  depends_on = [aws_instance.pedidos_db]
}

# Recurso. Define el rol de ejecución para la función Lambda.
# Este rol permite a Lambda escribir logs en CloudWatch.
resource "aws_iam_role" "lambda_execution_role" {
  name = "${var.project_prefix}-lambda-execution-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })

  tags = merge(local.common_tags, {
    Name = "${var.project_prefix}-lambda-role"
  })
}

# Recurso. Adjunta la política básica de ejecución de Lambda al rol.
resource "aws_iam_role_policy_attachment" "lambda_basic_execution" {
  role       = aws_iam_role.lambda_execution_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

# Recurso. Crea un archivo ZIP con el código de la función Lambda.
data "archive_file" "lambda_zip" {
  type        = "zip"
  output_path = "${path.module}/lambda_function.zip"

  source {
    content  = <<-EOT
import json
import urllib3
import os

# Deshabilitar advertencias de SSL
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def lambda_handler(event, context):
    """
    Función Lambda que cancela pedidos sin confirmar > 24 horas
    """
    
    # Obtener URL del microservicio desde variables de entorno
    ms_pedidos_url = os.environ.get('MS_PEDIDOS_URL')
    
    if not ms_pedidos_url:
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': 'MS_PEDIDOS_URL no configurada'
            })
        }
    
    http = urllib3.PoolManager()
    
    try:
        # 1. Obtener pedidos sin confirmar > 24 horas
        unconfirmed_url = f"{ms_pedidos_url}/pedidos/unconfirmed/"
        response = http.request('GET', unconfirmed_url)
        
        if response.status != 200:
            return {
                'statusCode': response.status,
                'body': json.dumps({
                    'error': 'Error al obtener pedidos sin confirmar',
                    'details': response.data.decode('utf-8')
                })
            }
        
        data = json.loads(response.data.decode('utf-8'))
        pedidos = data.get('pedidos', [])
        
        cancelados = 0
        errores = []
        
        # 2. Cancelar cada pedido encontrado
        for pedido in pedidos:
            pedido_id = pedido['id']
            cancel_url = f"{ms_pedidos_url}/pedidos/{pedido_id}/cancel/"
            
            cancel_body = json.dumps({
                'cancelado_por': 'automatico',
                'observaciones': 'Cancelado automáticamente por Lambda - No confirmado en 24 horas'
            })
            
            cancel_response = http.request(
                'POST',
                cancel_url,
                body=cancel_body,
                headers={'Content-Type': 'application/json'}
            )
            
            if cancel_response.status == 200:
                cancelados += 1
            else:
                errores.append({
                    'pedido_id': pedido_id,
                    'error': cancel_response.data.decode('utf-8')
                })
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': f'Proceso completado',
                'pedidos_encontrados': len(pedidos),
                'pedidos_cancelados': cancelados,
                'errores': errores
            })
        }
        
    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': 'Error en la función Lambda',
                'details': str(e)
            })
        }
EOT
    filename = "lambda_function.py"
  }
}

# Recurso. Define la función Lambda para cancelar pedidos sin confirmar.
resource "aws_lambda_function" "cancel_unconfirmed" {
  filename         = data.archive_file.lambda_zip.output_path
  function_name    = "${var.project_prefix}-cancel-unconfirmed"
  role            = aws_iam_role.lambda_execution_role.arn
  handler         = "lambda_function.lambda_handler"
  source_code_hash = data.archive_file.lambda_zip.output_base64sha256
  runtime         = "python3.12"
  timeout         = 60

  environment {
    variables = {
      MS_PEDIDOS_URL = "http://${aws_instance.pedidos_ms.public_ip}:8080"
    }
  }

  tags = merge(local.common_tags, {
    Name = "${var.project_prefix}-lambda-cancel"
  })

  depends_on = [aws_instance.pedidos_ms]
}

# Recurso. Define el rol de ejecución para EventBridge Scheduler.
resource "aws_iam_role" "scheduler_execution_role" {
  name = "${var.project_prefix}-scheduler-execution-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "scheduler.amazonaws.com"
        }
      }
    ]
  })

  tags = merge(local.common_tags, {
    Name = "${var.project_prefix}-scheduler-role"
  })
}

# Recurso. Política que permite a EventBridge invocar la función Lambda.
resource "aws_iam_role_policy" "scheduler_lambda_policy" {
  name = "${var.project_prefix}-scheduler-lambda-policy"
  role = aws_iam_role.scheduler_execution_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "lambda:InvokeFunction"
        ]
        Resource = aws_lambda_function.cancel_unconfirmed.arn
      }
    ]
  })
}

# Recurso. Define el EventBridge Scheduler que ejecuta la Lambda cada hora.
resource "aws_scheduler_schedule" "cancel_unconfirmed_schedule" {
  name       = "${var.project_prefix}-cancel-schedule"
  group_name = "default"

  flexible_time_window {
    mode = "OFF"
  }

  schedule_expression = "rate(1 hour)"

  target {
    arn      = aws_lambda_function.cancel_unconfirmed.arn
    role_arn = aws_iam_role.scheduler_execution_role.arn
  }

  depends_on = [
    aws_lambda_function.cancel_unconfirmed,
    aws_iam_role_policy.scheduler_lambda_policy
  ]
}

# Salida. Muestra la dirección IP pública de la instancia de Pedidos MS.
output "pedidos_ms_public_ip" {
  description = "Public IP address for the Pedidos Microservice instance"
  value       = aws_instance.pedidos_ms.public_ip
}

# Salida. Muestra las direcciones IP privadas de la instancia de la base de datos de Pedidos.
output "pedidos_db_private_ip" {
  description = "Private IP address for the Pedidos Database instance"
  value       = aws_instance.pedidos_db.private_ip
}

# Salida. Muestra el ARN de la función Lambda.
output "lambda_function_arn" {
  description = "ARN of the Lambda function for canceling unconfirmed orders"
  value       = aws_lambda_function.cancel_unconfirmed.arn
}

# Salida. Muestra el nombre del Scheduler.
output "scheduler_name" {
  description = "Name of the EventBridge Scheduler"
  value       = aws_scheduler_schedule.cancel_unconfirmed_schedule.name
}

# Salida. Muestra la URL completa del microservicio de Pedidos.
output "pedidos_ms_url" {
  description = "Complete URL for accessing the Pedidos Microservice"
  value       = "http://${aws_instance.pedidos_ms.public_ip}:8080"
}

# Salida. Muestra instrucciones de uso.
output "usage_instructions" {
  description = "Instructions for using the deployed infrastructure"
  value = <<-EOT
  
  ========================================
  WMS Pedidos Microservice - Deployment Complete
  ========================================
  
  1. Microservicio de Pedidos:
     URL: http://${aws_instance.pedidos_ms.public_ip}:8080
     
     Endpoints disponibles:
     - GET  /health/
     - GET  /pedidos/
     - POST /pedidos/create/
     - GET  /pedidos/unconfirmed/
     - POST /pedidos/<id>/cancel/
     - GET  /pedidos/stats/
  
  2. Para iniciar el servidor Django:
     ssh ubuntu@${aws_instance.pedidos_ms.public_ip}
     cd /opt/wms/wms-pedidos-microservice
     sudo ./venv/bin/python manage.py runserver 0.0.0.0:8080
  
  3. Lambda Function:
     Se ejecuta automáticamente cada 1 hora
     Cancela pedidos sin confirmar > 24 horas
  
  4. Para probar manualmente la Lambda:
     aws lambda invoke --function-name ${aws_lambda_function.cancel_unconfirmed.function_name} response.json
  
  ========================================
  EOT
}