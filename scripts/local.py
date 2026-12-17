"""Ejecuta la muestra con un PostgreSQL temporal y carga datos ficticios."""

import argparse
import csv
import os
import secrets
import shutil
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory, gettempdir
from urllib.request import ProxyHandler, build_opener

import psycopg
from psycopg import sql

from firered.db import BASE, ROL

RAIZ = Path(__file__).resolve().parents[1]
FRONTEND = RAIZ / "frontend"
ADMIN = "sample_cluster_admin"
SIN_VENTANA = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0


def binario(nombre):
    sufijo = ".exe" if os.name == "nt" else ""
    ubicaciones = []
    if os.getenv("FIRERED_PG_BIN"):
        ubicaciones.append(Path(os.environ["FIRERED_PG_BIN"]))
    pg_config = shutil.which("pg_config")
    if pg_config:
        bindir = subprocess.check_output([pg_config, "--bindir"], text=True).strip()
        ubicaciones.append(Path(bindir))
    if os.name == "nt":
        instalaciones = Path(os.environ.get("ProgramFiles", "")) / "PostgreSQL"
        versiones = (ruta for ruta in instalaciones.glob("*") if ruta.name.isdecimal())
        ubicaciones.extend(p / "bin" for p in sorted(versiones, key=lambda ruta: int(ruta.name), reverse=True))
    for base in ubicaciones:
        candidato = base / (nombre + sufijo)
        if candidato.is_file():
            return str(candidato)
    encontrado = shutil.which(nombre)
    if encontrado:
        return encontrado
    raise RuntimeError(f"Falta {nombre}. Instala PostgreSQL o define FIRERED_PG_BIN.")


def puerto_libre():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@contextmanager
def cluster():
    ambiente = {k: v for k, v in os.environ.items() if not k.upper().startswith("PG")}
    pg_ctl = binario("pg_ctl")
    initdb = binario("initdb")
    postgres = binario("postgres")
    with TemporaryDirectory(prefix="firered-ecommerce-db-") as temporal:
        raiz = Path(temporal).resolve()
        if raiz.parent != Path(gettempdir()).resolve() or not raiz.name.startswith("firered-ecommerce-db-"):
            raise RuntimeError("La ruta temporal está fuera del directorio previsto.")
        if os.name == "nt":
            identidad = subprocess.check_output(["whoami", "/user", "/fo", "csv", "/nh"], text=True)
            sid = next(csv.reader(identidad.splitlines()))[1]
            subprocess.run(
                ["icacls", str(raiz), "/inheritance:r", "/grant:r", f"*{sid}:(OI)(CI)F"],
                stdout=subprocess.DEVNULL, check=True,
            )
        else:
            raiz.chmod(0o700)
        datos = raiz / "cluster"
        clave_admin = secrets.token_hex(24)
        clave_app = secrets.token_hex(24)
        archivo_clave = raiz / "inicial.txt"
        archivo_clave.write_text(clave_admin + "\n", encoding="ascii")
        if os.name != "nt":
            archivo_clave.chmod(0o600)
        try:
            subprocess.run(
                [initdb, "-D", str(datos), f"--username={ADMIN}", "--pwfile", str(archivo_clave),
                 "--auth=scram-sha-256", "--encoding=UTF8", "--no-locale"],
                env=ambiente, stdout=subprocess.DEVNULL, check=True, timeout=120,
            )
        finally:
            archivo_clave.unlink(missing_ok=True)
        puerto = puerto_libre()
        base = [pg_ctl, "-D", str(datos)]
        comando = [postgres, "-D", str(datos), "-h", "127.0.0.1", "-p", str(puerto)]
        if os.name != "nt":
            comando.extend(["-k", ""])
        with (raiz / "postgres.log").open("wb") as log:
            proceso = subprocess.Popen(comando, cwd=raiz, env=ambiente, stdout=log,
                                       stderr=subprocess.STDOUT, creationflags=SIN_VENTANA)
        try:
            plazo = time.monotonic() + 18
            while True:
                if proceso.poll() is not None or time.monotonic() >= plazo:
                    raise RuntimeError("No arrancó el PostgreSQL temporal de la muestra.")
                try:
                    conn = psycopg.connect(host="127.0.0.1", port=puerto, dbname="postgres", user=ADMIN,
                                           password=clave_admin, autocommit=True, connect_timeout=2)
                    break
                except psycopg.OperationalError:
                    time.sleep(.15)
            with conn:
                directorio, puerto_real = conn.execute(
                    "SELECT current_setting('data_directory'), inet_server_port()",
                ).fetchone()
                if Path(directorio).resolve() != datos or puerto_real != puerto:
                    raise RuntimeError("La conexión no corresponde al clúster temporal recién creado.")
                conn.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {} NOSUPERUSER NOCREATEDB NOCREATEROLE")
                             .format(sql.Identifier(ROL), sql.Literal(clave_app)))
                conn.execute(sql.SQL("CREATE DATABASE {} OWNER {}").format(sql.Identifier(BASE), sql.Identifier(ROL)))
                conn.execute(sql.SQL("REVOKE CONNECT ON DATABASE {} FROM PUBLIC").format(sql.Identifier(BASE)))
            yield f"postgresql+psycopg://{ROL}:{clave_app}@127.0.0.1:{puerto}/{BASE}"
        finally:
            if proceso.poll() is None:
                try:
                    subprocess.run([*base, "-w", "-t", "10", "-m", "fast", "stop"],
                                   env=ambiente, stdout=subprocess.DEVNULL, timeout=15, check=True)
                    proceso.wait(timeout=10)
                except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                    if proceso.poll() is None:
                        proceso.terminate()
                        proceso.wait(timeout=10)



def esperar_http(proceso, url):
    cliente = build_opener(ProxyHandler({}))
    for _ in range(100):
        if proceso.poll() is not None:
            raise RuntimeError("El servidor de la muestra terminó antes de abrir el puerto.")
        try:
            with cliente.open(url + "/api/salud", timeout=1) as respuesta:
                if b"muestra-ficticia" in respuesta.read():
                    return
        except OSError:
            time.sleep(.1)
    raise RuntimeError("No respondió el servidor local de la muestra.")


def navegador(puerto, captura):
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if not npm:
        raise RuntimeError("Instala Node.js y npm para ejecutar Playwright.")
    url = f"http://127.0.0.1:{puerto}"
    servidor = [sys.executable, "-m", "uvicorn", "firered.api:app", "--host", "127.0.0.1",
                "--port", str(puerto), "--log-level", "warning"]
    with subprocess.Popen(servidor, cwd=RAIZ) as proceso:
        try:
            esperar_http(proceso, url)
            ambiente = dict(os.environ, FIRERED_SAMPLE_URL=url)
            if captura:
                destino = RAIZ / "docs" / "capturas"
                destino.mkdir(parents=True, exist_ok=True)
                ambiente["FIRERED_SAMPLE_CAPTURAS"] = str(destino)
            return subprocess.run([npm, "run", "test:e2e"], cwd=FRONTEND, env=ambiente).returncode
        finally:
            if proceso.poll() is None:
                proceso.terminate()
                proceso.wait(timeout=10)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("accion", choices=("serve", "test", "e2e"))
    parser.add_argument("--port", type=int)
    parser.add_argument("--capturas", action="store_true")
    args, resto = parser.parse_known_args()
    if args.accion != "test" and resto:
        parser.error("Solo test acepta argumentos adicionales de pytest.")
    if args.accion != "test" and not (FRONTEND / "dist" / "index.html").is_file():
        parser.error("Compila primero el frontend con npm --prefix frontend run build.")
    if args.port is not None and not 1024 <= args.port <= 65535:
        parser.error("Usa un puerto de loopback entre 1024 y 65535.")
    os.chdir(RAIZ)
    with cluster() as dsn:
        os.environ["FIRERED_SAMPLE_DSN"] = dsn
        from firered.preparar import preparar

        preparar()
        if args.accion == "test":
            entorno = dict(os.environ, FIRERED_SAMPLE_ISOLATED_TEST="1")
            return subprocess.run([sys.executable, "-m", "pytest", "-q", *resto], env=entorno).returncode
        puerto = args.port or puerto_libre()
        if args.accion == "e2e":
            return navegador(puerto, args.capturas)
        import uvicorn

        print(f"FireRed · muestra ficticia: http://127.0.0.1:{puerto} · Ctrl+C para detener", flush=True)
        uvicorn.run("firered.api:app", host="127.0.0.1", port=puerto)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130) from None
