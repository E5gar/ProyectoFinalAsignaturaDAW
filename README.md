# Mecánica Automotriz Todo Racing: sistema de órdenes de servicio

Sistema web para llevar las órdenes de servicio de un taller mecánico. Recepción registra el vehículo por placa, el mecánico diagnostica y arma el presupuesto, el cliente lo aprueba desde un enlace en su celular, y la orden avanza hasta la entrega con su historial, su stock de repuestos y sus indicadores por bahía.

Taller de referencia: Mecánica Automotriz Todo Racing, El Tambo, Huancayo.

## Arquitectura

El backend está dividido en 3 microservicios Django/DRF con bases de datos PostgreSQL independientes, detrás de un API Gateway en nginx:

| Servicio | Responsabilidad | Base de datos |
|---|---|---|
| `gateway` (nginx, puerto `8000`) | Punto de entrada único bajo `/api/`. Bloquea `/api/interno/`. | - |
| `servicios/usuarios` | Autenticación, roles, verificación interna de tokens y `/admin/`. | `usuarios` |
| `servicios/inventario` | Catálogo de repuestos, movimientos de stock y reserva todo o nada. | `inventario` |
| `servicios/ordenes` | Órdenes, vehículos, mecánicos, bahías, servicios, seguimiento público, indicadores y alertas. | `ordenes` |
| `frontend` | Aplicación SPA en React, Vite, Tailwind CSS y shadcn/ui. | - |

## Qué incluye

- Recepción de vehículos por placa, con checklist, kilometraje, combustible, daños y objetos dejados.
- Presupuesto con repuestos y mano de obra, con IGV desglosado.
- Aprobación del cliente desde un enlace público, con código de 4 dígitos y bloqueo tras 5 intentos fallidos.
- Reserva de stock de todo o nada entre `ordenes` e `inventario`, con compensación ante fallos.
- Devolución de repuestos sobrantes al stock y registro de mermas con reposición sin doble cobro.
- Estados de la orden desde Recibido hasta Entregado, con línea de tiempo, semáforo de atraso y reasignación de mecánico registrada.
- Asignación de mecánico y bahía, con una sola orden en reparación por bahía.
- Anulación con devolución de stock y reversión de estados cerrados o listos para administrador.
- Historial de visitas por placa y corrección de placas con auditoría.
- Indicadores por bahía (tiempo total, detenido y efectivo) y alertas de stock bajo, presupuestos sin respuesta y autos listos sin recoger.
- Administración de catálogos de repuestos, mecánicos, bahías y servicios, con ingreso de stock.
- Roles de usuario: administrador, recepción y mecánico.

## Tecnologías

| Parte | Herramientas |
|---|---|
| Microservicios | Python 3.12, Django 5.2, Django REST Framework |
| API Gateway | Nginx |
| Bases de datos | PostgreSQL 16 (una base por servicio) |
| Contenedores | Docker y Docker Compose |
| Pantallas | React con Vite, Tailwind CSS, shadcn/ui, Lucide, Recharts, Motion |

## Requisitos

- Docker y Docker Compose (para levantar los microservicios, bases de datos y gateway).
- Node.js y npm (para las pantallas).

## Levantar los microservicios

Desde la raíz del repositorio:

```powershell
docker compose up --build
```

Al iniciar, cada servicio aplica sus migraciones automáticamente y el API Gateway queda escuchando en `http://localhost:8000/api/`.

Para crear tu usuario administrador en `usuarios`:

```powershell
docker compose exec usuarios python manage.py createsuperuser
```

## Datos de demostración

Ejecuta los comandos en este orden (`ordenes` consulta a `usuarios` e `inventario`):

```powershell
docker compose exec usuarios python manage.py cargar_demo
docker compose exec inventario python manage.py cargar_demo
docker compose exec ordenes python manage.py cargar_demo
```

Solo funcionan con `DEBUG=True`. Cargan:

- Tres usuarios: `admin_demo`, `recepcion_demo` y `mecanico_demo`, todos con la clave `demo-taller-2026`.
- Tres mecánicos, tres bahías (una sin órdenes terminadas), diez repuestos (uno sin stock) y cuatro servicios.
- Seis órdenes, DEMO01 a DEMO06, en estados distintos. La orden DEMO04 queda en Presupuestado y se aprueba con el código `0104`.

## Pruebas

```powershell
docker compose exec usuarios python manage.py test
docker compose exec inventario python manage.py test
docker compose exec ordenes python manage.py test
```

Para comprobar migraciones pendientes en cada servicio:

```powershell
docker compose exec usuarios python manage.py makemigrations --check --dry-run
docker compose exec inventario python manage.py makemigrations --check --dry-run
docker compose exec ordenes python manage.py makemigrations --check --dry-run
```

## Pantallas

Todos los comandos se ejecutan desde la carpeta `frontend`:

```powershell
cd frontend
Copy-Item .env.example .env
npm ci
npm run dev
```

La variable `VITE_API_URL` del archivo `.env` apunta al gateway (`http://localhost:8000/api`). Las pantallas quedan en `http://localhost:5173`.

## Documentación de la API (Swagger / OpenAPI)

Cada microservicio expone su especificación OpenAPI 3 y su interfaz interactiva Swagger UI a través del gateway en `http://localhost:8000`:

| Servicio | Swagger UI | Esquema OpenAPI |
|---|---|---|
| `ordenes` | `http://localhost:8000/api/docs/` | `http://localhost:8000/api/schema/` |
| `usuarios` | `http://localhost:8000/api/auth/docs/` | `http://localhost:8000/api/auth/schema/` |
| `inventario` | `http://localhost:8000/api/repuestos/docs/` | `http://localhost:8000/api/repuestos/schema/` |

Para probar rutas protegidas desde Swagger UI, inicia sesión en `POST /api/auth/login/`, copia el token, haz clic en **Authorize** e ingresa `Token <tu_token>`.

## Roles

| Acción | Administrador | Recepción | Mecánico |
|---|---|---|---|
| Ver órdenes | Todas | Todas | Solo las suyas |
| Crear orden, entregar, anular | Sí | Sí | No |
| Asignar mecánico y bahía, fecha prometida y datos de revisión | Sí | Sí | No |
| Enviar presupuesto y reintentar la reserva de stock | Sí | Sí | No |
| Diagnóstico, notas, repuestos y mano de obra | Sí | No | Solo en sus órdenes |
| Cambiar el estado del taller, devolver sobrante y registrar merma | Sí | No | Solo en sus órdenes |
| Buscar vehículos y ver su historial | Sí | Sí | No |
| Alertas del taller | Sí | Sí | No |
| Indicadores, revertir estado y corregir placa | Sí | No | No |
| Leer catálogos | Sí | Sí | Sí |
| Crear, editar y desactivar catálogos e ingresar stock | Sí | No | No |

## API

Base: `/api` (en el gateway). Las rutas del personal llevan la cabecera `Authorization: Token <token>`, con el token que devuelve el inicio de sesión. Las rutas públicas no llevan sesión.

Todos los errores tienen la misma forma:

```json
{
  "codigo": "ORDEN_ABIERTA",
  "mensaje": "Texto en español listo para mostrar.",
  "detalle": {}
}
```

| Ruta | Servicio | Uso |
|---|---|---|
| `POST /auth/login/` | `usuarios` | Inicio de sesión: devuelve token, rol, usuario y nombre |
| `GET /repuestos/`, `POST /repuestos/`, `{id}/`, `POST {id}/ingreso/` | `inventario` | Catálogo de repuestos e ingresos de stock |
| `GET /vehiculos/{placa}/`, `historial/`, `PATCH {id}/corregir-placa/` | `ordenes` | Vehículos, historial y corrección de placa |
| `GET /ordenes/`, `POST /ordenes/`, `{id}/` (`GET`, `PATCH`) | `ordenes` | Listado, recepción y edición |
| `POST /ordenes/{id}/estado/`, `repuestos/`, `mano-obra/`, `presupuesto/enviar/`, `reservar/`, `entregar/`, `anular/`, `revertir/` | `ordenes` | Flujo completo de la orden |
| `GET /mecanicos/`, `/bahias/`, `/servicios/` (`POST`, `PATCH`, `DELETE` para admin) | `ordenes` | Catálogos operativos |
| `GET /indicadores/?desde=&hasta=` | `ordenes` | Indicadores por bahía |
| `GET /alertas/` | `ordenes` | Alertas combinando stock bajo de `inventario` y órdenes |
| `GET/POST /publico/seguimiento/{token}/` | `ordenes` | Seguimiento público y aprobación del cliente |

## Estructura

```
gateway/
  Dockerfile
  nginx.conf            enrutamiento hacia los microservicios
servicios/
  usuarios/             autenticación, roles y validación interna
  inventario/           repuestos y movimientos de stock
  ordenes/              órdenes, vehículos, seguimiento e indicadores
frontend/               pantallas en React y Vite
docker-compose.yml      orquestación de servicios, bases de datos y gateway
```

## Despliegue en producción (Render, Aiven, Cloudflare Pages y UptimeRobot)

Para publicar la arquitectura de microservicios en la nube:

1. **Aiven (PostgreSQL):** dentro de tu instancia PostgreSQL crea 3 bases de datos lógicas (`usuarios`, `inventario`, `ordenes`) y usa `DB_SSLMODE=require`.
2. **Render (3 microservicios + gateway):**
   - `todo-racing-usuarios` (raíz `servicios/usuarios`, Python, `gunicorn config.wsgi:application --workers 2`, build con `collectstatic --noinput && migrate`, salud `/api/salud/`).
   - `todo-racing-inventario` (raíz `servicios/inventario`, Python, `gunicorn`, salud `/api/salud/`).
   - `todo-racing-ordenes` (raíz `servicios/ordenes`, Python, `gunicorn`, salud `/api/salud/`).
   - `todo-racing-api` (raíz `gateway`, Docker, recibe `USUARIOS_URL`, `INVENTARIO_URL` y `ORDENES_URL` de Render, salud `/salud/`).
   - Comparte la misma `INTERNAL_API_KEY` en `usuarios`, `inventario` y `ordenes`, y configura `ALLOWED_HOSTS=.onrender.com`, `CSRF_TRUSTED_ORIGINS` (URL del gateway en `usuarios`) y `CORS_ALLOWED_ORIGINS` (dominio de Cloudflare Pages).
3. **Cloudflare Pages (`frontend`):** configura `VITE_API_URL` apuntando al gateway (`https://<tu-gateway>.onrender.com/api`) y `VITE_DATOS_SIMULADOS=false`.
4. **UptimeRobot:** agrega monitores cada 12 minutos para `/salud/` del gateway y `/api/salud/` de cada microservicio.

## Parámetros

Los valores del negocio viven en `servicios/ordenes/taller/constantes.py`: IGV, vigencia del presupuesto y del enlace, intentos y minutos de bloqueo, umbrales de alertas y el límite de peticiones del enlace público.

## Créditos

Fotos de Pexels:

- `frontend/public/img/login.jpg`: [Paco DP](https://www.pexels.com/es-es/foto/taller-de-coches-rusticos-con-herramientas-y-maquinaria-34337558/).
- `frontend/public/img/seguimiento.jpg`: [Jose Ricardo Barraza Morachis](https://www.pexels.com/es-es/foto/industria-vehiculo-tecnologia-tienda-4116196/).

Logo: versión digital de la identidad de Mecánica Automotriz Todo Racing, usada para identificar al taller de referencia.
