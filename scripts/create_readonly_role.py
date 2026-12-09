from getpass import getpass

from psycopg2 import sql

from app.database import engine

ROLE = "ask_reader"
TABLES = ["orders", "order_steps", "employees"]
STATEMENT_TIMEOUT = "3s"

print(f"Database: {engine.url.host}/{engine.url.database}")
if input(f"Create role {ROLE!r} in THIS database? Type 'yes': ") != "yes":
    raise SystemExit("Aborted, nothing changed.")

password = getpass("Password for the new role: ")
if len(password) < 16:
    raise SystemExit("Password must be at least 16 characters, nothing changed.")

role = sql.Identifier(ROLE)
statements = [
    sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(role, sql.Literal(password)),
    sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(
        sql.Identifier(engine.url.database), role
    ),
    sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(role),
    sql.SQL("GRANT SELECT ON {} TO {}").format(
        sql.SQL(", ").join(sql.Identifier(table) for table in TABLES), role
    ),
    sql.SQL("ALTER ROLE {} SET statement_timeout = {}").format(
        role, sql.Literal(STATEMENT_TIMEOUT)
    ),
]

connection = engine.raw_connection()
try:
    with connection.cursor() as cursor:
        for statement in statements:
            cursor.execute(statement)
    connection.commit()
finally:
    connection.close()

print(f"Role {ROLE!r} created with SELECT on: {', '.join(TABLES)}")
