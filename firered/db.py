import os
from contextlib import contextmanager

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

BASE = "firered_ecommerce"
ROL = "firered_sample"


def motor_muestra():
    entrada = os.environ.get("FIRERED_SAMPLE_DSN")
    if not entrada:
        raise RuntimeError("Inicia con scripts.local o Docker Compose.")
    url = make_url(entrada)
    if (url.drivername != "postgresql+psycopg" or url.database != BASE or url.username != ROL
            or url.host not in {"127.0.0.1", "db"} or not url.port or not url.password or url.query):
        raise RuntimeError("La conexión debe corresponder a la base exclusiva de la muestra.")
    motor = create_engine(url, pool_pre_ping=True, isolation_level="READ COMMITTED")
    with motor.connect() as conn:
        identidad = tuple(conn.execute(text("SELECT current_database(), current_user")).one())
    if identidad != (BASE, ROL):
        motor.dispose()
        raise RuntimeError("La identidad de PostgreSQL no corresponde a la muestra.")
    return motor


def sesiones(motor):
    return sessionmaker(motor, expire_on_commit=False)


@contextmanager
def transaccion(fabrica):
    with fabrica.begin() as sesion:
        yield sesion
