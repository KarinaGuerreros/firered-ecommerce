from uuid import UUID, uuid4

from sqlalchemy import BigInteger, ForeignKey, Text, Uuid
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Mapeo de las tablas creadas por la migración de la muestra."""


class Producto(Base):
    __tablename__ = "producto"
    slug: Mapped[str] = mapped_column(Text, primary_key=True)
    nombre: Mapped[str] = mapped_column(Text)
    descripcion: Mapped[str] = mapped_column(Text)
    familia: Mapped[str] = mapped_column(Text)
    arte: Mapped[str] = mapped_column(Text)
    orden: Mapped[int]


class Variante(Base):
    __tablename__ = "variante"
    id: Mapped[int] = mapped_column(primary_key=True)
    producto: Mapped[str] = mapped_column(ForeignKey("producto.slug"))
    talla: Mapped[str] = mapped_column(Text)
    color: Mapped[str] = mapped_column(Text)
    precio_centimos: Mapped[int]


class Saldo(Base):
    __tablename__ = "saldo_stock"
    variante_id: Mapped[int] = mapped_column(ForeignKey("variante.id"), primary_key=True)
    fisico: Mapped[int]
    reservado: Mapped[int]


class Comprador(Base):
    __tablename__ = "comprador_demo"
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    huella: Mapped[str] = mapped_column(Text, unique=True)


class Pedido(Base):
    __tablename__ = "pedido"
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    comprador_id: Mapped[UUID] = mapped_column(ForeignKey("comprador_demo.id"))
    clave: Mapped[UUID]
    huella: Mapped[str] = mapped_column(Text)
    estado: Mapped[str] = mapped_column(Text)
    total_centimos: Mapped[int] = mapped_column(BigInteger)


class Linea(Base):
    __tablename__ = "pedido_linea"
    pedido_id: Mapped[UUID] = mapped_column(ForeignKey("pedido.id"), primary_key=True)
    variante_id: Mapped[int] = mapped_column(ForeignKey("variante.id"), primary_key=True)
    nombre: Mapped[str] = mapped_column(Text)
    talla: Mapped[str] = mapped_column(Text)
    color: Mapped[str] = mapped_column(Text)
    cantidad: Mapped[int]
    precio_centimos: Mapped[int]


class Pago(Base):
    __tablename__ = "pago_simulado"
    pedido_id: Mapped[UUID] = mapped_column(ForeignKey("pedido.id"), primary_key=True)
    importe_centimos: Mapped[int] = mapped_column(BigInteger)
    estado: Mapped[str] = mapped_column(Text)
    incidencia: Mapped[str | None] = mapped_column(Text)


class Reserva(Base):
    __tablename__ = "reserva"
    pedido_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    variante_id: Mapped[int] = mapped_column(primary_key=True)
    cantidad: Mapped[int]


class Movimiento(Base):
    __tablename__ = "movimiento_stock"
    pedido_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    variante_id: Mapped[int] = mapped_column(primary_key=True)
    delta_fisico: Mapped[int]
    delta_reservado: Mapped[int]
