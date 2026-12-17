# Pruebas y resultados

## PostgreSQL real

Desde la raíz, ejecuta `python -m scripts.local test` con Python del entorno virtual. El comando crea un clúster temporal en loopback, con roles y credenciales propios, y ejecuta las pruebas únicamente sobre ese clúster.

- El caso de la última unidad pone dos transacciones en marcha con una barrera y comprueba que tienen PID distintos. Una confirma la reserva y la prueba observa espera de bloqueo de la otra conexión. Al liberar la primera transacción, la segunda registra el cobro recibido sin stock.
- El pedido con varias líneas conserva el saldo cuando alguna falta. Otra prueba inyecta un fallo controlado después de escribir dos reservas y dos movimientos y verifica que el punto de guardado los revierte sin perder la incidencia ficticia.
- La API rechaza cantidades inválidas, un precio o total manipulados y accesos ajenos. También se comprueban reintentos y precios históricos.

[Código de las pruebas](../tests/test_ultima_unidad.py)

## Frontend y navegador

```powershell
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
```

Para el navegador, instala Chromium con `npx playwright install chromium` desde `frontend` o, en Windows con Edge instalado, usa:

```powershell
$env:FIRERED_SAMPLE_BROWSER = 'msedge'
.\.venv\Scripts\python.exe -m scripts.local e2e
```

El recorrido abre dos contextos independientes. Cada contexto registra un pedido, después el navegador confirma ambos cobros y comprueba las pantallas de pago y de incidencia. La competencia simultánea y la espera en PostgreSQL se comprueban en la suite de backend. Para volver a generar las imágenes de revisión usa `e2e --capturas`.

## Evidencias

[Catálogo](capturas/catalogo.png) · [Reserva confirmada](capturas/reserva.png) · [Incidencia](capturas/incidencia.png)

La revisión en Windows utilizó Python 3.12.16, Node.js 24.22.1 y PostgreSQL 18.6. Pasaron 13 pruebas de backend, seis de frontend, TypeScript, la compilación y un recorrido en Edge. En GitHub Actions se verificaron las dependencias y pruebas en Linux, el recorrido con Chromium y el arranque de Docker Compose con su PostgreSQL 18. El trabajo de Compose esperó la comprobación de salud y consultó los tres productos ficticios. [Ejecución verificada](https://github.com/KarinaGuerreros/firered-ecommerce/actions/runs/50146514081) La compilación emitió advertencias sobre la directiva «use client» de React Router y produjo los archivos de la tienda.
