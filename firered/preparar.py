from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy.dialects.postgresql import insert

from firered.db import motor_muestra
from firered.modelos import Producto, Saldo, Variante

PRODUCTOS = (
    dict(slug="casaca-alba", nombre="Casaca Alba", descripcion="Corte recto y botones al tono. Elige una talla para ver su disponibilidad.",
         familia="Prendas", arte="casaca", orden=1),
    dict(slug="bolso-lino", nombre="Bolso Lino", descripcion="Bolso de formato amplio con dos opciones de color.",
         familia="Accesorios", arte="bolso", orden=2),
    dict(slug="cuaderno-bruma", nombre="Cuaderno Bruma", descripcion="Cuaderno de tapa ilustrada para notas y bocetos.",
         familia="Papelería", arte="cuaderno", orden=3),
)
VARIANTES = (
    dict(id=1, producto="casaca-alba", talla="M", color="Rosa antiguo", precio_centimos=14900),
    dict(id=2, producto="casaca-alba", talla="L", color="Rosa antiguo", precio_centimos=14900),
    dict(id=3, producto="bolso-lino", talla="Única", color="Arena", precio_centimos=6500),
    dict(id=4, producto="bolso-lino", talla="Única", color="Arcilla", precio_centimos=6500),
    dict(id=5, producto="cuaderno-bruma", talla="A5", color="Vino", precio_centimos=3200),
)
FISICO_INICIAL = (1, 3, 5, 0, 7)


def preparar():
    motor = motor_muestra()
    try:
        with motor.begin() as conn:
            cfg = Config()
            cfg.set_main_option("script_location", str(Path(__file__).resolve().parents[1] / "migrations"))
            cfg.attributes["connection"] = conn
            command.upgrade(cfg, "head")
            conn.execute(insert(Producto).values(list(PRODUCTOS)).on_conflict_do_nothing())
            conn.execute(insert(Variante).values(list(VARIANTES)).on_conflict_do_nothing())
            conn.execute(insert(Saldo).values([
                dict(variante_id=variante["id"], fisico=fisico, reservado=0)
                for variante, fisico in zip(VARIANTES, FISICO_INICIAL, strict=True)
            ]).on_conflict_do_nothing())
    finally:
        motor.dispose()


if __name__ == "__main__":
    preparar()
