from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.staticfiles import StaticFiles

from firered import servicio
from firered.db import motor_muestra, sesiones, transaccion
from firered.esquemas import CrearPedido, ErrorVista, PedidoVista, ProductoVista, SesionVista
from firered.modelos import Comprador

bearer = HTTPBearer(auto_error=False, scheme_name="SesionFicticia")
ERRORES = {code: {"model": ErrorVista} for code in (401, 404, 409)}
DIST = Path(__file__).resolve().parents[1] / "frontend" / "dist"


@asynccontextmanager
async def ciclo(app):
    motor = motor_muestra()
    app.state.sesiones = sesiones(motor)
    try:
        yield
    finally:
        motor.dispose()


def fabrica(request: Request):
    return request.app.state.sesiones


def comprador(request: Request, credencial: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    if credencial is None or len(credencial.credentials) != 43:
        raise HTTPException(401, "Abre una sesión ficticia antes de registrar un pedido.")
    with fabrica(request)() as s:
        id_ = s.scalar(select(Comprador.id).where(Comprador.huella == servicio.huella_token(credencial.credentials)))
    if id_ is None:
        raise HTTPException(401, "La sesión ficticia caducó. Inicia otra para continuar.")
    return id_


Titular = Annotated[UUID, Depends(comprador)]


class Sitio(StaticFiles):
    async def get_response(self, path, scope):
        secciones = Path(path).parts
        if path in {".", "", "carrito"} or (len(secciones) == 2 and secciones[0] in {"producto", "pedido"}):
            path = "index.html"
        return await super().get_response(path, scope)


def crear_app(static=True):
    app = FastAPI(
        title="FireRed · Muestra local", version="1.0.0", lifespan=ciclo,
        docs_url=None, redoc_url=None,
        description="Catálogo, pedidos y cobros ficticios en una instancia PostgreSQL de demostración.",
    )
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @app.exception_handler(servicio.NoEncontrado)
    async def no_encontrado(_, error):
        return JSONResponse({"detail": str(error)}, status_code=404)

    @app.exception_handler(servicio.Conflicto)
    async def conflicto(_, error):
        return JSONResponse({"detail": str(error)}, status_code=409)

    @app.get("/api/salud", tags=["Muestra"])
    def salud():
        return {"entorno": "muestra-ficticia"}

    @app.get("/api/catalogo", tags=["Catálogo"])
    def listar(request: Request) -> list[ProductoVista]:
        return servicio.catalogo(fabrica(request))

    @app.get("/api/catalogo/{slug}", tags=["Catálogo"], responses={404: ERRORES[404]})
    def detalle(slug: str, request: Request) -> ProductoVista:
        productos = servicio.catalogo(fabrica(request), slug)
        if not productos:
            raise servicio.NoEncontrado("No se encontró el producto.")
        return productos[0]

    @app.post("/api/sesiones", status_code=201, tags=["Muestra"])
    def sesion_ficticia(request: Request) -> SesionVista:
        """Crea un comprador ficticio sin solicitar datos personales."""
        return SesionVista(token=servicio.nueva_sesion(fabrica(request)))

    @app.post("/api/pedidos", status_code=201, tags=["Pedidos"], responses=ERRORES)
    def pedir(
        datos: CrearPedido, request: Request, titular: Titular,
        clave: Annotated[UUID, Header(alias="Idempotency-Key")],
    ) -> PedidoVista:
        """Crea un pedido pendiente sin modificar el stock reservado."""
        return servicio.crear_pedido(fabrica(request), titular, clave, datos)

    @app.get("/api/pedidos/{id_}", tags=["Pedidos"], responses={code: ERRORES[code] for code in (401, 404)})
    def pedido(id_: UUID, request: Request, titular: Titular) -> PedidoVista:
        with fabrica(request)() as s:
            return servicio.vista(s, servicio.buscar_pedido(s, id_, titular))

    @app.post("/api/pedidos/{id_}/pago-simulado", tags=["Pedidos"], responses={code: ERRORES[code] for code in (401, 404)})
    def pago_simulado(id_: UUID, request: Request, titular: Titular) -> PedidoVista:
        """Registra un cobro ficticio idempotente y trata de reservar el inventario completo."""
        with transaccion(fabrica(request)) as s:
            return servicio.confirmar_pago(s, id_, titular)

    if static and DIST.is_dir():
        app.mount("/", Sitio(directory=DIST), name="tienda")
    return app


app = crear_app()
