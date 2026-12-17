# FireRed | Tienda de ropa y arte

**Karina Guerreros Huanca · Creadora del proyecto y responsable de las decisiones comerciales y funcionales**

Estudio Ingeniería de Sistemas e Informática en la Universidad Tecnológica del Perú. Creé FireRed para gestionar mi emprendimiento de ropa y arte.

Cuando una persona pregunta por una casaca a través de WhatsApp, todavía puede decidir no comprarla. Si separo la última unidad en ese momento, otra persona podría perder la oportunidad de comprarla. Por eso decidí reservar las prendas al confirmar el pago.

Esta selección de mi proyecto comercial privado permite seguir esa decisión desde la elección de talla en React hasta la actualización del inventario en PostgreSQL. Los productos y los pagos son ficticios.

![Catálogo de FireRed en ejecución local, con Casaca Alba, Bolso Lino y Cuaderno Bruma](docs/capturas/catalogo.png)

**Para probar el caso**, abre dos ventanas privadas independientes, registra en ambas un pedido de la **Casaca Alba, talla M**, y confirma los dos pagos ficticios. Compara el estado de cada pedido.

## Revisa el proyecto en cinco minutos

| Archivo | Qué buscar |
| --- | --- |
| [Pantalla React](frontend/src/catalogo.tsx) | Elección de talla y color, unidades disponibles y entrada al carrito. |
| [Rutas FastAPI](firered/api.py) | Alta de comprador ficticio, titularidad del pedido y confirmación simulada. |
| [Servicio transaccional](firered/servicio.py) | Precio histórico, bloqueo ordenado de saldos y tratamiento del cobro sin existencias. |
| [Prueba concurrente](tests/test_ultima_unidad.py) | Dos conexiones PostgreSQL, espera de bloqueo observada e idempotencia al repetir el cobro. |

```mermaid
flowchart LR
    A["React · variante y carrito"] --> B["FastAPI · pedido pendiente"]
    B --> C["Confirmar pago ficticio"]
    C --> D["PostgreSQL · bloquear saldos"]
    D -->|"Stock suficiente"| E["Cobro aprobado y reserva"]
    D -->|"Sin stock"| F["Cobro recibido y pedido en revisión"]
```

| Momento | Físico | Reservado | Disponible | Pedidos |
| --- | ---: | ---: | ---: | --- |
| Dos pedidos pendientes | 1 | 0 | 1 | Ambos pendientes |
| Dos pagos confirmados | 1 | 1 | 0 | Uno pagado y otro en revisión por falta de stock |
| Reintento del pago ganador | 1 | 1 | 0 | Se conserva una sola reserva y un solo movimiento |

## Ejecutar la muestra

Usa **Python 3.12**, **Node.js 24** y los binarios de **PostgreSQL 18**. En Windows, el iniciador encuentra la instalación estándar o acepta `FIRERED_PG_BIN` apuntando a su carpeta de binarios. Desde la raíz:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
.\.venv\Scripts\python.exe -m scripts.local serve --port 8077
```

Abre **http://127.0.0.1:8077**. `/openapi.json` expone OpenAPI en el mismo origen. El iniciador genera credenciales efímeras, aplica la migración y carga tres productos ficticios. Detén la muestra con **Ctrl+C** en esa terminal. Cada inicio con este comando crea una base temporal nueva y al detenerlo se elimina esa instancia.

```powershell
.\.venv\Scripts\python.exe -m scripts.local test -k test_ultima_unidad_concurrente
.\.venv\Scripts\python.exe -m scripts.local test
npm.cmd --prefix frontend test
```

[Pruebas y navegador](docs/pruebas.md) · [Docker Compose y limpieza](docs/arquitectura.md#ejecutar-con-docker-compose) · [Procedencia](docs/procedencia.md)

## Alcance y verificación

La muestra cubre catálogo, variantes, carrito, pedidos propios, precio histórico, pago ficticio y reservas. El cobro sin stock registra el importe recibido y deja el pedido en revisión. La entrega física, el panel comercial y los proveedores de pagos reales permanecen fuera de la muestra.

**Verificado en Windows:** 13 pruebas de backend sobre PostgreSQL, 6 de frontend, revisión de tipos, compilación y un recorrido en Edge con dos compradores. Compose y GitHub Actions quedan preparados para una validación posterior en un entorno compatible.

## Mi participación

Definí cuándo se reserva una prenda, cómo debe quedar un pago que llega sin stock y qué información debe conservar el pedido si el precio cambia. Usé Codex como herramienta de desarrollo para preparar la extracción y verificarla mediante pruebas y recorridos registrados.

[Perfil de Karina en GitHub](https://github.com/KarinaGuerreros)
