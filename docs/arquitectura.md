# Arquitectura y ejecución

## Recorrido de datos

React y TypeScript presentan las variantes y conservan el carrito en la sesión del navegador. FastAPI sirve la aplicación compilada y la API en el mismo origen. PostgreSQL almacena compradores ficticios, pedidos, precios históricos, cobros y movimientos.

Un comprador se crea con un token aleatorio de la muestra que se guarda en el navegador. PostgreSQL recibe su huella. Las rutas filtran cada pedido por el comprador asociado. La confirmación solo existe en esta aplicación de demostración y no conecta con un proveedor externo.

El servidor lee el precio de cada variante. Si el precio enviado para revisión difiere, responde con un conflicto. Registra los precios y atributos de la venta como líneas históricas. Un pedido pendiente deja el saldo intacto.

Al confirmar, el servicio bloquea la fila del pedido y después los saldos de las variantes en orden estable. Valida la disponibilidad de todo el pedido antes de escribir reservas y movimientos. El punto de guardado de PostgreSQL permite revertir esas escrituras y guardar el cobro ficticio con su incidencia. Una clave única por pedido protege el cobro. Cada pareja pedido-variante aparece como máximo una vez en reservas y kardex.

[Aplicación](../firered/api.py) · [Servicio](../firered/servicio.py) · [Migración](../migrations/versions/0001_muestra.py)

## Rutas HTTP

| Método y ruta | Comportamiento |
| --- | --- |
| `GET /api/catalogo` y `GET /api/catalogo/{slug}` | Lista y ficha con precios y saldo por variante. |
| `POST /api/sesiones` | Alta de una sesión ficticia con token bearer. |
| `POST /api/pedidos` | Crea el pedido del titular. Usa `Idempotency-Key` para reintentos. |
| `GET /api/pedidos/{id}` | Devuelve las líneas históricas y el estado al titular. |
| `POST /api/pedidos/{id}/pago-simulado` | Registra el único cobro ficticio y la reserva o incidencia. |

El servidor expone `/openapi.json` de forma local. La tienda y el contrato se pueden consultar durante la demostración sin descargar recursos visuales de terceros.

## Ejecutar con Docker Compose

Requiere Docker con el complemento Compose. Este perfil crea una base propia con un volumen persistente y publica solo la tienda en loopback. En un directorio recién clonado, crea `.env` con dos contraseñas desechables diferentes de 32 caracteres hexadecimales. El siguiente ejemplo usa Python 3.12 para generarlas sin mostrarlas en pantalla. Si existe `.env`, el modo exclusivo `x` evita sobrescribirlo.

```powershell
python -c "import secrets; f=open('.env','x'); print('SAMPLE_DB_PASSWORD='+secrets.token_hex(16), 'SAMPLE_ADMIN_PASSWORD='+secrets.token_hex(16), sep=chr(10), file=f); f.close()"
docker compose -p firered-ecommerce-demo config --quiet
docker compose -p firered-ecommerce-demo up -d --build --wait --wait-timeout 90
```

Abre `http://127.0.0.1:8077`. Si necesitas otro puerto, configura `SAMPLE_PORT` en `.env` antes de iniciar. Para detener y conservar pedidos entre sesiones usa `docker compose -p firered-ecommerce-demo down`. Para reiniciar con los ejemplos originales, el comando `docker compose -p firered-ecommerce-demo down -v` elimina únicamente el volumen dedicado del proyecto Compose indicado.

El iniciador local de Windows ofrece una alternativa aislada y temporal. [Comandos locales](../README.md#ejecutar-la-muestra) · [Compose](../compose.yaml) · [Automatización](../.github/workflows/pruebas.yml)
