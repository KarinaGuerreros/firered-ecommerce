# FireRed — E-commerce Full Stack

<img src="docs/marca/firered-horizontal.webp" alt="Logotipo oficial de FireRed · Ropa y Arte" width="280">

**Karina Guerreros Huanca · Creadora y responsable funcional del proyecto**

Estudiante de Ingeniería de Sistemas e Informática en la Universidad Tecnológica del Perú.

Creé FireRed para gestionar mi emprendimiento de ropa y arte. Cuando una persona pregunta por una casaca, todavía puede decidir si la compra. Reservar la última unidad en ese momento podría dejar a otra persona sin la prenda. Por eso decidí reservar el inventario al confirmar el pago.

Esta selección de mi plataforma comercial muestra esa decisión de principio a fin. El catálogo, los compradores y los cobros son ficticios.

[![Estado de las pruebas en la rama principal](https://github.com/KarinaGuerreros/firered-ecommerce/actions/workflows/pruebas.yml/badge.svg?branch=main&event=push)](https://github.com/KarinaGuerreros/firered-ecommerce/actions/workflows/pruebas.yml)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB)](#tecnologías)
[![PostgreSQL 18](https://img.shields.io/badge/PostgreSQL-18-4169E1)](#tecnologías)

## Capturas

![Catálogo ficticio con tres productos y sus precios en soles](docs/capturas/catalogo.png)

| Reserva confirmada | Cobro recibido sin stock |
| --- | --- |
| [![Pedido pagado con inventario reservado](docs/capturas/reserva.png)](docs/capturas/reserva.png) | [![Pedido en revisión por falta de stock](docs/capturas/incidencia.png)](docs/capturas/incidencia.png) |

## Tecnologías

- **Frontend.** React y TypeScript con Vite. Vitest cubre la lógica del carrito y Playwright recorre el flujo en navegador.
- **Backend.** Python 3.12, FastAPI, SQLAlchemy y Alembic. El contrato se sirve en `/openapi.json`.
- **Persistencia y automatización.** PostgreSQL, Docker Compose y GitHub Actions.

## Funcionalidades

El cliente consulta el catálogo, elige talla y color, revisa la disponibilidad y edita su carrito. Una sesión ficticia permite registrar y consultar los pedidos propios. El servidor guarda el precio de cada línea al crear el pedido. Al confirmar el cobro simulado, registra la reserva completa o deja el ingreso ficticio en revisión si el stock ya se reservó.

## Revisa el proyecto en cinco minutos

| Archivo | Qué buscar |
| --- | --- |
| [Pantalla de React](frontend/src/catalogo.tsx) | Elección de talla y color, inventario disponible y entrada al carrito. [Rutas del frontend](frontend/src/tienda.tsx) |
| [API de FastAPI](firered/api.py) | Sesión ficticia, acceso a pedidos del comprador y confirmación del cobro simulado. |
| [Servicio transaccional](firered/servicio.py) | Bloqueo ordenado de saldos, reserva completa e incidencia económica. |
| [Prueba concurrente](tests/test_ultima_unidad.py) | Dos conexiones PostgreSQL, espera real de bloqueo y reintento del cobro ganador. |
| [Modelos](firered/modelos.py) · [Migración pública](migrations/versions/0001_muestra.py) | Relaciones y restricciones para pedidos, pagos, reservas y movimientos. |
| [Arquitectura](docs/arquitectura.md) | Recorrido de datos, rutas HTTP y arranque con Docker Compose. |

## Arquitectura y estructura

React envía solicitudes a FastAPI en el mismo origen. El servicio de pedidos valida el carrito y utiliza transacciones de PostgreSQL para registrar pagos y reservas. Los límites del flujo se describen en la [documentación de arquitectura](docs/arquitectura.md).

- [frontend/](frontend/) · Interfaz, pruebas del carrito y recorrido de navegador.
- [firered/](firered/) · API, modelos, servicio de pedidos y carga de datos ficticios.
- [migrations/](migrations/) y [tests/](tests/) · Esquema de la muestra y pruebas de integración.
- [scripts/](scripts/) y [docs/](docs/) · Arranque aislado, documentación y capturas.

## Instalación y ejecución

Necesitas **Python 3.12**, **Node.js 24** y los binarios de **PostgreSQL 18**. En Windows se detecta la instalación estándar de PostgreSQL. También puedes definir `FIRERED_PG_BIN` con la carpeta de binarios.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
.\.venv\Scripts\python.exe -m scripts.local serve --port 8077
```

Abre **http://127.0.0.1:8077**. El iniciador crea una instancia temporal, aplica la migración y carga los ejemplos. **Ctrl+C** detiene la aplicación y limpia su instancia. [Instalación con Docker Compose](docs/arquitectura.md#ejecutar-con-docker-compose)

## Pruebas automatizadas

```powershell
.\.venv\Scripts\python.exe -m scripts.local test
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run typecheck
```

La revisión en Windows registró **13 pruebas de backend, 6 de frontend**, comprobación de tipos, compilación y un recorrido en Edge. GitHub Actions también verificó las pruebas en Linux y el arranque de la tienda con Docker Compose. [Resultados y reproducción en navegador](docs/pruebas.md)

## ¿Cómo evitar que dos clientes compren la última unidad?

Un pedido pendiente deja el saldo intacto. Al confirmar el cobro ficticio, la transacción bloquea el pedido y luego las filas de stock en un orden estable. Las transacciones que compiten por el mismo saldo se serializan. La segunda observa la reserva de la primera y conserva su cobro como incidencia.

```mermaid
flowchart LR
    A["React · dos pedidos pendientes"] --> B["FastAPI · confirmar cobros ficticios"]
    B --> C["PostgreSQL · bloquear saldos"]
    C -->|"Disponible"| D["Cobro aprobado y reserva"]
    C -->|"Agotado"| E["Cobro registrado y pedido en revisión"]
```

| Momento | Físico | Reservado | Disponible | Resultado |
| --- | ---: | ---: | ---: | --- |
| Dos pedidos pendientes | 1 | 0 | 1 | Ninguno reserva |
| Confirmaciones concurrentes | 1 | 1 | 0 | Una reserva y una incidencia |
| Reintento del cobro ganador | 1 | 1 | 0 | Se conserva una sola reserva y un solo movimiento |

```powershell
.\.venv\Scripts\python.exe -m scripts.local test -k test_ultima_unidad_concurrente
```

La prueba observa una espera real por bloqueo en PostgreSQL. También puedes abrir la muestra en dos ventanas privadas independientes, registrar sendos pedidos de la **Casaca Alba, talla M** y comparar las dos confirmaciones ficticias.

## Decisiones técnicas

- **Precio histórico.** El servidor valida el precio actual al crear el pedido y guarda el importe de la línea. Las consultas históricas usan ese valor aunque cambie el catálogo.
- **Idempotencia.** Una clave por comprador protege el alta de pedidos y cada pedido admite un solo cobro simulado. Repetir la confirmación devuelve el resultado registrado.
- **Reversión transaccional.** Un punto de guardado revierte una reserva incompleta. El registro del cobro y su incidencia se conservan.

## Limitaciones

La muestra está pensada para ejecutarse de forma aislada con sesiones y datos ficticios. El flujo termina en la reserva o en la incidencia y deja fuera el despacho, la administración comercial y las pasarelas de pago reales.

## Autoría y derechos

Definí cuándo se reserva una prenda, cómo debe quedar un pago que llega sin stock y qué información conserva un pedido si cambia el precio. Usé Codex como herramienta de desarrollo para preparar la selección y realizar las verificaciones documentadas.

Esta muestra se presenta para evaluación técnica y portafolio profesional. **Derechos reservados sobre las contribuciones originales de Karina Guerreros Huanca.** La marca y el logotipo se incluyen con autorización para este portafolio. Las dependencias mantienen sus propias licencias y avisos. [Aviso de derechos](DERECHOS.md) · [Procedencia](docs/procedencia.md) · [Perfil de Karina en GitHub](https://github.com/KarinaGuerreros)
