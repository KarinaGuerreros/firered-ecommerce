# Procedencia de la muestra

FireRed nació como un proyecto comercial privado de Karina Guerreros Huanca. Esta selección mantiene su decisión de reservar al confirmar el pago y conserva la atribución. El desarrollo de la muestra empleó Codex.

| Parte | Extracción o adaptación |
| --- | --- |
| [Inventario y pedidos](../firered/servicio.py) | Se adaptaron el bloqueo ordenado de inventario, el cálculo de disponibilidad, la creación de una reserva y el registro de movimientos. El pedido conserva importes y atributos, y la conciliación ficticia registra el ingreso sin stock. |
| [Unidad de trabajo](../firered/db.py) | Se conserva la transacción acotada a la operación y se restringe el acceso a la base propia de esta muestra. |
| [Interfaz](../frontend/src/catalogo.tsx) | Se adaptaron el flujo de catálogo y selección de variante y la presentación de moneda en soles. La tienda, el carrito y el contexto ficticio se redujeron al circuito que se puede verificar localmente. |
| [Rutas y modelo](../firered/api.py) | La identidad efímera, los datos ficticios, la migración independiente y el cobro simulado pertenecen a la muestra. |
| [Aislamiento](../scripts/local.py) | Se adaptó el patrón de clúster efímero en loopback, verificación del directorio de datos y cierre del proceso propio. |

La identidad visual usa tipografías del sistema y dibujos originales en CSS. Las capturas muestran el funcionamiento local con datos ficticios. Las dependencias de terceros se instalan desde sus registros conservando sus licencias y avisos. El [aviso de derechos](../DERECHOS.md) describe el alcance de la publicación.

El [logotipo horizontal](marca/firered-horizontal.webp) corresponde a la marca oficial de FireRed y está autorizado para el portafolio. Las capturas conservan la marca tipográfica de la demostración.
