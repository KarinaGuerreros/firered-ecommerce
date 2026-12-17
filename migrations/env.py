from alembic import context

conexion = context.config.attributes.get("connection")
if conexion is None:
    raise RuntimeError("Usa la preparación segura de la muestra para migrar.")

context.configure(connection=conexion)
with context.begin_transaction():
    context.run_migrations()
