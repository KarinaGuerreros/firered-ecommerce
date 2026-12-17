from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StrictInt, model_validator

Positivo = Annotated[StrictInt, Field(ge=1, le=2_147_483_647)]
Cantidad = Annotated[StrictInt, Field(ge=1, le=20)]


class Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LineaSolicitada(Entrada):
    variante_id: Positivo
    cantidad: Cantidad
    precio_centimos: Positivo


class CrearPedido(Entrada):
    lineas: Annotated[list[LineaSolicitada], Field(min_length=1, max_length=12)]

    @model_validator(mode="after")
    def variantes_distintas(self):
        if len({linea.variante_id for linea in self.lineas}) != len(self.lineas):
            raise ValueError("Cada variante debe aparecer en una única línea.")
        return self


class VarianteVista(BaseModel):
    id: int
    talla: str
    color: str
    precio_centimos: int
    fisico: int
    reservado: int
    disponible: int


class ProductoVista(BaseModel):
    slug: str
    nombre: str
    descripcion: str
    familia: str
    arte: str
    variantes: list[VarianteVista]


class LineaVista(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    variante_id: int
    nombre: str
    talla: str
    color: str
    cantidad: int
    precio_centimos: int


class PagoVista(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    importe_centimos: int
    estado: Literal["APROBADO", "RECIBIDO_SIN_STOCK"]
    incidencia: str | None


class PedidoVista(BaseModel):
    id: UUID
    estado: Literal["PENDIENTE_PAGO", "PAGADO", "PAGO_EN_REVISION"]
    total_centimos: int
    lineas: list[LineaVista]
    pago: PagoVista | None


class SesionVista(BaseModel):
    token: str


class ErrorVista(BaseModel):
    detail: str
