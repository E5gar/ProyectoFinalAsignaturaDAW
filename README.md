# Mecánica Automotriz Todo Racing: sistema de órdenes de servicio

Sistema web para llevar las órdenes de servicio de un taller mecánico. Recepción registra el vehículo por placa, el mecánico diagnostica y arma el presupuesto, el cliente lo aprueba desde un enlace en su celular, y la orden avanza hasta la entrega con su historial, su stock de repuestos y sus indicadores por bahía.

Taller de referencia: Mecánica Automotriz Todo Racing, El Tambo, Huancayo.

## Qué incluye

- Recepción de vehículos por placa, con checklist, kilometraje, combustible, daños y objetos dejados.
- Presupuesto con repuestos y mano de obra, con IGV desglosado.
- Aprobación del cliente desde un enlace público, con código de 4 dígitos y bloqueo tras 5 intentos fallidos.
- Reserva de stock de todo o nada, sin descontar dos veces.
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
| Servidor | Python 3.12, Django 5.2, Django REST Framework |
| Base de datos | PostgreSQL |
| Pantallas | React con Vite, Tailwind CSS, shadcn/ui, Lucide, Recharts, Motion |

## Requisitos

- Python 3.12 o superior.
- PostgreSQL. Con otra base de datos las restricciones y el bloqueo de filas no funcionan igual.
- Node.js y npm, para las pantallas.

## Servidor

Todos los comandos se ejecutan desde la carpeta `backend`.

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

En macOS o Linux, la activación es `source venv/bin/activate`.

Crea la base de datos:

```powershell
psql -U postgres -c "CREATE DATABASE taller;"
```

Crea el archivo `.env` a partir del ejemplo y completa los valores:

```powershell
Copy-Item .env.example .env
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
```

| Variable | Qué poner |
|---|---|
| `SECRET_KEY` | La clave que imprimió el comando anterior, entre comillas simples |
| `DEBUG` | `True` en desarrollo |
| `DB_NAME` | `taller` |
| `DB_USER` | El usuario de tu PostgreSQL |
| `DB_PASSWORD` | La contraseña de tu PostgreSQL |
| `DB_HOST` | `localhost` |
| `DB_PORT` | `5432` |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:5173` |

El archivo `.env` nunca se sube al repositorio.

Aplica las migraciones y arranca el servidor:

```powershell
python manage.py migrate
python manage.py runserver
```

La API queda en `http://localhost:8000/api/`.

Para entrar con tu propio usuario administrador:

```powershell
python manage.py createsuperuser
```

## Datos de demostración

```powershell
python manage.py cargar_demo
```

El comando borra los datos del taller de tu base local y carga datos ficticios. Solo funciona con `DEBUG=True`. No toca otros usuarios, como el que creaste con `createsuperuser`.

Carga:

- Tres usuarios: `admin_demo`, `recepcion_demo` y `mecanico_demo`, todos con la clave `demo-taller-2026`.
- Tres mecánicos, tres bahías (una sin órdenes terminadas), diez repuestos (uno sin stock) y cuatro servicios.
- Seis órdenes, DEMO01 a DEMO06, en estados distintos.

Al terminar imprime, para cada orden, su código y su enlace de seguimiento. La orden DEMO04 queda en Presupuestado: se aprueba desde su enlace con el código `0104`.

## Pruebas

```powershell
python manage.py test taller
python manage.py makemigrations --check --dry-run
```

El usuario de PostgreSQL necesita permiso para crear bases, porque las pruebas crean una base temporal. El segundo comando debe responder `No changes detected`.

## Pantallas

Todos los comandos se ejecutan desde la carpeta `frontend`.

```powershell
cd frontend
Copy-Item .env.example .env
npm ci
npm run dev
```

La variable `VITE_API_URL` del archivo `.env` apunta a la API, por ejemplo `http://localhost:8000/api`. Las pantallas quedan en `http://localhost:5173`.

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

Base: `/api`. Las rutas del personal llevan la cabecera `Authorization: Token <token>`, con el token que devuelve el inicio de sesión. Las rutas públicas no llevan sesión.

Todos los errores tienen la misma forma:

```json
{
  "codigo": "ORDEN_ABIERTA",
  "mensaje": "Texto en español listo para mostrar.",
  "detalle": {}
}
```

| Ruta | Uso |
|---|---|
| `POST /auth/login/` | Inicio de sesión: devuelve token, rol, usuario y nombre |
| `GET /vehiculos/{placa}/` | Datos del vehículo, propietario, último kilometraje y orden abierta |
| `GET /vehiculos/{placa}/historial/` | Visitas anteriores del vehículo |
| `PATCH /vehiculos/{id}/corregir-placa/` | Corregir placa con registro en auditoría (solo administrador) |
| `GET /ordenes/?estado=&buscar=` | Lista, con filtro por estado y búsqueda por placa, cliente o número |
| `POST /ordenes/` | Crear orden. Responde 201 si es nueva y 200 si se repite la clave de idempotencia |
| `GET /ordenes/{id}/` | Detalle con ítems, totales, semáforo e historial |
| `PATCH /ordenes/{id}/` | Editar los campos permitidos según el rol |
| `POST /ordenes/{id}/estado/` | Cambio de estado del taller |
| `GET /ordenes/{id}/historial/` | Línea de tiempo de cambios de la orden |
| `POST /ordenes/{id}/repuestos/` | Agregar repuesto |
| `POST /ordenes/{id}/mano-obra/` | Agregar trabajo |
| `DELETE /ordenes/{id}/repuestos/{item}/` | Quitar repuesto |
| `DELETE /ordenes/{id}/mano-obra/{item}/` | Quitar trabajo |
| `POST /ordenes/{id}/repuestos/{item}/devolver/` | Devolver repuesto sobrante al stock y dejar de cobrarlo |
| `POST /ordenes/{id}/repuestos/{item}/merma/` | Registrar repuesto defectuoso y reponer desde stock |
| `POST /ordenes/{id}/presupuesto/enviar/` | Enviar o reenviar el presupuesto |
| `POST /ordenes/{id}/reservar/` | Reintentar la reserva de stock |
| `POST /ordenes/{id}/entregar/` | Entregar con nombre y DNI de quien recoge |
| `POST /ordenes/{id}/anular/` | Anular con motivo |
| `POST /ordenes/{id}/revertir/` | Revertir de Listo a En reparación o de Entregado a Listo (solo administrador) |
| `GET /repuestos/`, `/mecanicos/`, `/bahias/`, `/servicios/` | Listar catálogos (con `?incluir_inactivos=1` para administrador) |
| `POST` y `{id}/` (`GET`, `PATCH`, `DELETE`) en catálogos | Crear, consultar, editar y desactivar registros (solo administrador) |
| `POST /repuestos/{id}/ingreso/` | Registrar ingreso de stock (solo administrador) |
| `GET /indicadores/?desde=&hasta=` | Indicadores por bahía |
| `GET /alertas/` | Repuestos con stock bajo, presupuestos sin respuesta y autos listos sin recoger |
| `GET /publico/seguimiento/{token}/` | Vista del cliente, sin sesión |
| `POST /publico/seguimiento/{token}/decision/` | Aprobar o rechazar, sin sesión |

## Estructura

```
backend/
  config/               ajustes y rutas generales
  taller/
    models.py           tablas
    constantes.py       estados, transiciones y parámetros
    excepciones.py      errores con código estable
    services.py         reglas de negocio
    serializers.py      qué entra y qué sale por la API
    permissions.py      permisos por rol
    views.py, urls.py
    management/commands/cargar_demo.py
    tests/
frontend/
  public/img/           fotos del proyecto
  public/fonts/         tipografías
  src/                  pantallas, componentes y cliente de la API
```

## Parámetros

Los valores del negocio viven en `backend/taller/constantes.py`: IGV, vigencia del presupuesto y del enlace, intentos y minutos de bloqueo, umbrales de alertas y el límite de peticiones del enlace público.

## Créditos

Fotos de Pexels:

- `frontend/public/img/login.jpg`: [Paco DP](https://www.pexels.com/es-es/foto/taller-de-coches-rusticos-con-herramientas-y-maquinaria-34337558/).
- `frontend/public/img/seguimiento.jpg`: [Jose Ricardo Barraza Morachis](https://www.pexels.com/es-es/foto/industria-vehiculo-tecnologia-tienda-4116196/).

Logo: versión digital de la identidad de Mecánica Automotriz Todo Racing, usada para identificar al taller de referencia.
