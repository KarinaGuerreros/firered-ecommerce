from collections import Counter
from collections.abc import Iterable
from hashlib import sha256
from json import dumps
from secrets import token_urlsafe

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from firered.db import transaccion
from firered.esquemas import LineaVista, PagoVista, PedidoVista, ProductoVista, VarianteVista
from firered.modelos import Comprador, Linea, Movimiento, Pago, Pedido, Producto, Reserva, Saldo, Variante


class Conflicto(Exception):
    pass


class StockInsuficiente(Conflicto):
    pass


class NoEncontrado(Exception):
    pass


def huella_token(token: str) -> str:
    return sha256(token.encode()).hexdigest()


def nueva_sesion(fabrica) -> str:
    token = token_urlsafe(32)
    with transaccion(fabrica) as s:
        s.add(Comprador(huella=huella_token(token)))
    return token


def catalogo(fabrica, slug=None) -> list[ProductoVista]:
    consulta = (
        select(Producto, Variante, Saldo)
        .join(Variante, Variante.producto == Producto.slug)
        .join(Saldo, Saldo.variante_id == Variante.id)
        .order_by(Producto.orden, Variante.id)
    )
    if slug is not None:
        consulta = consulta.where(Producto.slug == slug)
    productos = {}
    with fabrica() as s:
        for p, v, saldo in s.execute(consulta):
            if p.slug not in productos:
                productos[p.slug] = ProductoVista(
                    slug=p.slug, nombre=p.nombre, descripcion=p.descripcion,
                    familia=p.familia, arte=p.arte, variantes=[],
                )
            productos[p.slug].variantes.append(VarianteVista(
                id=v.id, talla=v.talla, color=v.color, precio_centimos=v.precio_centimos,
                fisico=saldo.fisico, reservado=saldo.reservado, disponible=saldo.fisico - saldo.reservado,
            ))
    return list(productos.values())


def buscar_pedido(s, id_, comprador, *, bloquear=False):
    consulta = select(Pedido).where(Pedido.id == id_, Pedido.comprador_id == comprador)
    pedido = s.scalar(consulta.with_for_update() if bloquear else consulta)
    if pedido is None:
        raise NoEncontrado("El pedido no existe en esta sesión de ejemplo.")
    return pedido


def lineas_pedido(s, id_):
    return tuple(s.scalars(select(Linea).where(Linea.pedido_id == id_).order_by(Linea.variante_id)))


def vista(s, pedido):
    pago = s.get(Pago, pedido.id)
    return PedidoVista(
        id=pedido.id, estado=pedido.estado, total_centimos=pedido.total_centimos,
        lineas=[LineaVista.model_validate(linea) for linea in lineas_pedido(s, pedido.id)],
        pago=PagoVista.model_validate(pago) if pago is not None else None,
    )


def crear_pedido(fabrica, comprador, clave, datos):
    ordenadas = sorted(datos.lineas, key=lambda linea: linea.variante_id)
    firma = sha256(dumps([linea.model_dump() for linea in ordenadas], sort_keys=True).encode()).hexdigest()
    with transaccion(fabrica) as s:
        # Serializa reintentos de la misma clave, incluso antes de que exista el pedido.
        s.execute(select(func.pg_advisory_xact_lock(int.from_bytes(clave.bytes[:8], "big", signed=True))))
        previo = s.scalar(select(Pedido).where(Pedido.comprador_id == comprador, Pedido.clave == clave))
        if previo is not None:
            if previo.huella != firma:
                raise Conflicto("Esta clave ya se usó con otro carrito.")
            return vista(s, previo)
        pedido = Pedido(comprador_id=comprador, clave=clave, huella=firma, estado="PENDIENTE_PAGO", total_centimos=0)
        s.add(pedido)
        s.flush()
        for entrada in ordenadas:
            registro = s.execute(
                select(Variante, Producto.nombre, Saldo)
                .join(Producto, Producto.slug == Variante.producto)
                .join(Saldo, Saldo.variante_id == Variante.id)
                .where(Variante.id == entrada.variante_id)
            ).one_or_none()
            if registro is None:
                raise NoEncontrado("Una variante del carrito ya no está disponible.")
            variante, nombre, saldo = registro
            if variante.precio_centimos != entrada.precio_centimos:
                raise Conflicto("El precio cambió. Revisa el catálogo y actualiza el carrito.")
            if saldo.fisico - saldo.reservado < entrada.cantidad:
                raise StockInsuficiente("La cantidad supera la disponibilidad actual.")
            pedido.total_centimos += variante.precio_centimos * entrada.cantidad
            s.add(Linea(
                pedido_id=pedido.id, variante_id=variante.id, nombre=nombre, talla=variante.talla,
                color=variante.color, cantidad=entrada.cantidad, precio_centimos=variante.precio_centimos,
            ))
        s.flush()
        return vista(s, pedido)


def bloquear_saldos(sesion: Session, variantes: Iterable[int]) -> dict[int, Saldo]:
    ids = set(variantes)
    consulta = (
        select(Saldo).where(Saldo.variante_id.in_(ids))
        .order_by(Saldo.variante_id).with_for_update()
    )
    saldos = {fila.variante_id: fila for fila in sesion.scalars(consulta)}
    if saldos.keys() != ids:
        raise RuntimeError("Falta el saldo de una variante.")
    return saldos


def reservar(s, pedido, items):
    cantidades = Counter()
    for item in items:
        cantidades[item.variante_id] += item.cantidad
    saldos = bloquear_saldos(s, cantidades)
    if any(saldos[id_].fisico - saldos[id_].reservado < cantidad for id_, cantidad in cantidades.items()):
        raise StockInsuficiente("Pago ficticio recibido sin existencias para todas las líneas.")
    for item in items:
        saldos[item.variante_id].reservado += item.cantidad
        s.add(Reserva(pedido_id=pedido.id, variante_id=item.variante_id, cantidad=item.cantidad))
    s.flush()
    for item in items:
        s.add(Movimiento(
            pedido_id=pedido.id, variante_id=item.variante_id,
            delta_fisico=0, delta_reservado=item.cantidad,
        ))
    s.flush()


def confirmar_pago(s, id_, comprador):
    """Registra un cobro ficticio por pedido dentro de la transacción del llamador."""
    pedido = buscar_pedido(s, id_, comprador, bloquear=True)
    if s.get(Pago, pedido.id) is not None:
        return vista(s, pedido)
    incidencia = None
    try:
        # La incidencia se guarda aunque el intento de reservar todas las líneas revierta.
        with s.begin_nested():
            reservar(s, pedido, lineas_pedido(s, pedido.id))
    except StockInsuficiente as error:
        incidencia = str(error)
    pedido.estado = "PAGO_EN_REVISION" if incidencia else "PAGADO"
    s.add(Pago(
        pedido_id=pedido.id, importe_centimos=pedido.total_centimos,
        estado="RECIBIDO_SIN_STOCK" if incidencia else "APROBADO", incidencia=incidencia,
    ))
    s.flush()
    return vista(s, pedido)
