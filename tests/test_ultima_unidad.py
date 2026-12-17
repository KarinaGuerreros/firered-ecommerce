import os
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text

from firered import servicio
from firered.api import crear_app
from firered.db import motor_muestra, sesiones
from firered.modelos import Comprador, Movimiento, Pago, Reserva, Saldo
from firered.preparar import preparar


@pytest.fixture()
def entorno():
    if os.environ.get("FIRERED_SAMPLE_ISOLATED_TEST") != "1":
        pytest.fail("Ejecuta python -m scripts.local test para crear una instancia desechable.")
    motor = motor_muestra()
    try:
        with motor.begin() as conn:
            conn.execute(text("TRUNCATE producto, comprador_demo CASCADE"))
        preparar()
        with TestClient(crear_app(static=False), base_url="http://127.0.0.1") as cliente:
            yield cliente, sesiones(motor)
    finally:
        motor.dispose()


def crear_sesion(cliente):
    r = cliente.post("/api/sesiones")
    assert r.status_code == 201
    return {"Authorization": "Bearer " + r.json()["token"]}


def agregar(variante=1, cantidad=1, precio=14900):
    return {"variante_id": variante, "cantidad": cantidad, "precio_centimos": precio}


def pedir(cliente, autorizacion, lineas, *, clave=None):
    respuesta = cliente.post("/api/pedidos", headers={
        **autorizacion, "Idempotency-Key": str(clave or uuid4()),
    }, json={"lineas": lineas})
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def saldos(fabrica, variante=1):
    with fabrica() as s:
        saldo = s.get(Saldo, variante)
        return saldo.fisico, saldo.reservado, saldo.fisico - saldo.reservado


def test_ultima_unidad_concurrente(entorno):
    cliente, fabrica = entorno
    sesiones_http = [crear_sesion(cliente), crear_sesion(cliente)]
    pedidos = [pedir(cliente, auth, [agregar()]) for auth in sesiones_http]
    assert all(p["estado"] == "PENDIENTE_PAGO" and p["pago"] is None for p in pedidos)
    assert saldos(fabrica) == (1, 0, 1)
    barrera = Barrier(2, timeout=8)
    en_reserva = Event()
    permitir_commit = Event()
    pids = [None, None]

    def confirmar(indice):
        with fabrica.begin() as s:
            pids[indice] = s.scalar(select(func.pg_backend_pid()))
            comprador = s.scalar(select(Comprador.id).where(
                Comprador.huella == servicio.huella_token(sesiones_http[indice]["Authorization"].split()[1]),
            ))
            barrera.wait()
            resultado = servicio.confirmar_pago(s, UUID(pedidos[indice]["id"]), comprador)
            if resultado.estado == "PAGADO":
                en_reserva.set()
                assert permitir_commit.wait(10)
            return resultado

    espera_observada = False
    with ThreadPoolExecutor(2) as grupo:
        tareas = [grupo.submit(confirmar, i) for i in range(2)]
        try:
            assert en_reserva.wait(8)
            assert pids[0] != pids[1] and all(pids)
            plazo = time.monotonic() + 5
            while time.monotonic() < plazo:
                with fabrica() as s:
                    espera_observada = bool(s.scalar(text("""
                        SELECT EXISTS(SELECT 1 FROM pg_stat_activity
                        WHERE pid IN (:primero, :segundo) AND wait_event_type = 'Lock')
                    """), {"primero": pids[0], "segundo": pids[1]}))
                if espera_observada:
                    break
                time.sleep(.02)
        finally:
            permitir_commit.set()
        resultados = [tarea.result(timeout=10) for tarea in tareas]
    assert espera_observada, "PostgreSQL debe observar espera real de bloqueo entre compradores"
    assert {resultado.estado for resultado in resultados} == {"PAGADO", "PAGO_EN_REVISION"}
    assert saldos(fabrica) == (1, 1, 0)

    ganador = next(i for i, r in enumerate(resultados) if r.estado == "PAGADO")
    segundo = 1 - ganador
    assert resultados[segundo].pago.estado == "RECIBIDO_SIN_STOCK"
    assert resultados[segundo].pago.importe_centimos == 14900
    for indice in (ganador, segundo):
        repetido = cliente.post(f"/api/pedidos/{pedidos[indice]['id']}/pago-simulado", headers=sesiones_http[indice])
        assert repetido.json() == resultados[indice].model_dump(mode="json")

    with fabrica() as s:
        assert s.scalar(select(func.count()).select_from(Pago)) == 2
        assert s.scalar(select(func.count()).select_from(Reserva)) == 1
        movimiento = s.scalar(select(Movimiento))
        assert movimiento.pedido_id == resultados[ganador].id
        assert (movimiento.delta_fisico, movimiento.delta_reservado) == (0, 1)
        assert s.scalar(select(func.count()).select_from(Movimiento)) == 1


def test_ruta_pago_y_api_de_catalogo(entorno):
    cliente, fabrica = entorno
    assert len(cliente.get("/api/catalogo").json()) == 3
    assert cliente.get("/api/catalogo/casaca-alba").json()["variantes"][0]["disponible"] == 1
    assert cliente.get("/api/catalogo/ausente").status_code == 404
    auth = crear_sesion(cliente)
    pedido = pedir(cliente, auth, [agregar()])
    r = cliente.post(f"/api/pedidos/{pedido['id']}/pago-simulado", headers=auth)
    assert r.status_code == 200 and r.json()["estado"] == "PAGADO"
    assert saldos(fabrica) == (1, 1, 0)


def test_pedido_ajeno_y_falta_de_sesion(entorno):
    cliente, _ = entorno
    titular = crear_sesion(cliente)
    ajeno = crear_sesion(cliente)
    pedido = pedir(cliente, titular, [agregar()])
    ruta = f"/api/pedidos/{pedido['id']}"
    assert cliente.get(ruta, headers=titular).status_code == 200
    assert cliente.get(ruta).status_code == 401
    assert cliente.get(ruta, headers=ajeno).status_code == 404
    assert cliente.post(ruta + "/pago-simulado", headers=ajeno).status_code == 404


@pytest.mark.parametrize("cantidad", [0, -1, 1.5, "1", True, 21])
def test_rechaza_cantidades_invalidas(entorno, cantidad):
    cliente, _ = entorno
    auth = {**crear_sesion(cliente), "Idempotency-Key": str(uuid4())}
    assert cliente.post("/api/pedidos", headers=auth, json={"lineas": [agregar(cantidad=cantidad)]}).status_code == 422


def test_precio_manipulado_y_total_ajeno_al_contrato(entorno):
    cliente, _ = entorno
    auth = {**crear_sesion(cliente), "Idempotency-Key": str(uuid4())}
    assert cliente.post("/api/pedidos", headers=auth,
                        json={"lineas": [agregar(precio=1)]}).status_code == 409
    assert cliente.post("/api/pedidos", headers=auth,
                        json={"lineas": [agregar()], "total_centimos": 1}).status_code == 422


def test_pedido_conserva_precio_e_idempotencia(entorno):
    cliente, fabrica = entorno
    autorizacion, clave = crear_sesion(cliente), uuid4()
    datos = [agregar()]
    primero = pedir(cliente, autorizacion, datos, clave=clave)
    assert pedir(cliente, autorizacion, datos, clave=clave) == primero
    conflicto = cliente.post("/api/pedidos", headers={**autorizacion, "Idempotency-Key": str(clave)},
                             json={"lineas": [agregar(cantidad=2)]})
    assert conflicto.status_code == 409
    with fabrica.begin() as s:
        s.execute(text("UPDATE variante SET precio_centimos = 17900 WHERE id = 1"))
    ruta = f"/api/pedidos/{primero['id']}"
    assert cliente.get(ruta, headers=autorizacion).json()["lineas"][0]["precio_centimos"] == 14900
    assert cliente.post(ruta + "/pago-simulado", headers=autorizacion).json()["pago"]["importe_centimos"] == 14900


def test_varias_lineas_revierten_ante_faltante_real(entorno):
    cliente, fabrica = entorno
    titular, otro = crear_sesion(cliente), crear_sesion(cliente)
    pedido = pedir(cliente, titular, [agregar(), agregar(variante=2, cantidad=2)])
    previo = pedir(cliente, otro, [agregar()])
    cliente.post(f"/api/pedidos/{previo['id']}/pago-simulado", headers=otro)
    r = cliente.post(f"/api/pedidos/{pedido['id']}/pago-simulado", headers=titular)
    assert r.json()["estado"] == "PAGO_EN_REVISION"
    assert saldos(fabrica, 2) == (3, 0, 3)
    with fabrica() as s:
        id_ = UUID(pedido["id"])
        assert s.scalar(select(Reserva).where(Reserva.pedido_id == id_)) is None
        assert s.scalar(select(Movimiento).where(Movimiento.pedido_id == id_)) is None


def test_savepoint_revierte_dos_reservas_ya_escritas(entorno, monkeypatch):
    cliente, fabrica = entorno
    titular = crear_sesion(cliente)
    pedido = pedir(cliente, titular, [agregar(), agregar(variante=2)])
    original = servicio.reservar

    def fallar_despues_de_escribir(s, pedido, items):
        original(s, pedido, items)
        assert s.scalar(select(func.count()).select_from(Reserva)) == 2
        assert s.scalar(select(func.count()).select_from(Movimiento)) == 2
        raise servicio.StockInsuficiente("Fallo controlado después de escribir ambas líneas.")

    monkeypatch.setattr(servicio, "reservar", fallar_despues_de_escribir)
    resultado = cliente.post(f"/api/pedidos/{pedido['id']}/pago-simulado", headers=titular)
    assert resultado.json()["pago"]["estado"] == "RECIBIDO_SIN_STOCK"
    assert saldos(fabrica, 1) == (1, 0, 1)
    assert saldos(fabrica, 2) == (3, 0, 3)
    with fabrica() as s:
        assert s.scalar(select(func.count()).select_from(Reserva)) == 0
        assert s.scalar(select(func.count()).select_from(Movimiento)) == 0
        assert s.scalar(select(func.count()).select_from(Pago)) == 1
