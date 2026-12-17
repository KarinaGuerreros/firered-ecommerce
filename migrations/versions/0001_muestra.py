"""Catálogo, pedidos, reservas y cobros ficticios de la muestra."""
from alembic import op

revision = "0001_muestra"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    CREATE TABLE producto (
        slug TEXT PRIMARY KEY, nombre TEXT NOT NULL, descripcion TEXT NOT NULL,
        familia TEXT NOT NULL, arte TEXT NOT NULL, orden INTEGER NOT NULL UNIQUE
    );
    CREATE TABLE variante (
        id INTEGER PRIMARY KEY, producto TEXT NOT NULL REFERENCES producto(slug),
        talla TEXT NOT NULL, color TEXT NOT NULL, precio_centimos INTEGER NOT NULL CHECK (precio_centimos > 0),
        UNIQUE (producto, talla, color)
    );
    CREATE TABLE saldo_stock (
        variante_id INTEGER PRIMARY KEY REFERENCES variante(id),
        fisico INTEGER NOT NULL, reservado INTEGER NOT NULL CHECK (fisico >= reservado AND reservado >= 0)
    );
    CREATE TABLE comprador_demo (id UUID PRIMARY KEY, huella TEXT NOT NULL UNIQUE);
    CREATE TABLE pedido (
        id UUID PRIMARY KEY, comprador_id UUID NOT NULL REFERENCES comprador_demo(id),
        clave UUID NOT NULL, huella TEXT NOT NULL, total_centimos BIGINT NOT NULL CHECK (total_centimos >= 0),
        estado TEXT NOT NULL CHECK (estado IN ('PENDIENTE_PAGO', 'PAGADO', 'PAGO_EN_REVISION')),
        UNIQUE (comprador_id, clave)
    );
    CREATE TABLE pedido_linea (
        pedido_id UUID NOT NULL REFERENCES pedido(id), variante_id INTEGER NOT NULL REFERENCES variante(id),
        nombre TEXT NOT NULL, talla TEXT NOT NULL, color TEXT NOT NULL,
        cantidad INTEGER NOT NULL CHECK (cantidad BETWEEN 1 AND 20),
        precio_centimos INTEGER NOT NULL CHECK (precio_centimos > 0),
        PRIMARY KEY (pedido_id, variante_id)
    );
    CREATE TABLE pago_simulado (
        pedido_id UUID PRIMARY KEY REFERENCES pedido(id),
        importe_centimos BIGINT NOT NULL CHECK (importe_centimos > 0),
        estado TEXT NOT NULL CHECK (estado IN ('APROBADO', 'RECIBIDO_SIN_STOCK')),
        incidencia TEXT,
        CHECK ((incidencia IS NULL) = (estado = 'APROBADO'))
    );
    CREATE TABLE reserva (
        pedido_id UUID NOT NULL, variante_id INTEGER NOT NULL, cantidad INTEGER NOT NULL CHECK (cantidad > 0),
        PRIMARY KEY (pedido_id, variante_id),
        FOREIGN KEY (pedido_id, variante_id) REFERENCES pedido_linea(pedido_id, variante_id)
    );
    CREATE TABLE movimiento_stock (
        pedido_id UUID NOT NULL, variante_id INTEGER NOT NULL,
        delta_fisico INTEGER NOT NULL CHECK (delta_fisico = 0),
        delta_reservado INTEGER NOT NULL CHECK (delta_reservado > 0),
        PRIMARY KEY (pedido_id, variante_id),
        FOREIGN KEY (pedido_id, variante_id) REFERENCES reserva(pedido_id, variante_id)
    );
    """)


def downgrade():
    for tabla in ("movimiento_stock", "reserva", "pago_simulado", "pedido_linea", "pedido",
                  "comprador_demo", "saldo_stock", "variante", "producto"):
        op.drop_table(tabla)
