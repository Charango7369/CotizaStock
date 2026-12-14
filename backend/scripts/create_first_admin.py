import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.modules.auth.models import User, UserRole
from app.modules.auth.service import hash_password
from app.modules.inventario.models import Almacen, Negocio


def create_first_admin():
    """Inicializa el primer negocio, almacén principal y superadmin vía variables de entorno."""
    database_url = os.environ.get("DATABASE_URL", "").strip()
    if not database_url:
        print("Error: Falta la variable DATABASE_URL")
        sys.exit(1)
    if database_url.startswith("postgres://"):
        database_url = "postgresql+psycopg2://" + database_url[len("postgres://"):]
    elif database_url.startswith("postgresql://"):
        database_url = "postgresql+psycopg2://" + database_url[len("postgresql://"):]

    negocio_nombre = os.environ.get("INIT_NEGOCIO_NOMBRE", "Negocio Principal CotizaStock")
    negocio_propietario = os.environ.get("INIT_NEGOCIO_PROPIETARIO", "Administrador")
    negocio_telefono = os.environ.get("INIT_NEGOCIO_TELEFONO", "")
    negocio_moneda = os.environ.get("INIT_NEGOCIO_MONEDA", "BOB")
    admin_email = os.environ.get("INIT_ADMIN_EMAIL", "admin@cotizastock.local")
    admin_password = os.environ.get("INIT_ADMIN_PASSWORD")
    admin_nombre = os.environ.get("INIT_ADMIN_NOMBRE", "Superadministrador")

    if not admin_password:
        print("Error: Define INIT_ADMIN_PASSWORD en el entorno antes de ejecutar este script.")
        sys.exit(1)

    engine = create_engine(database_url)
    Session = sessionmaker(bind=engine)
    db = Session()

    try:
        negocio = db.query(Negocio).first()
        if not negocio:
            negocio = Negocio(
                nombre=negocio_nombre,
                propietario=negocio_propietario,
                telefono=negocio_telefono or None,
                moneda=negocio_moneda,
            )
            db.add(negocio)
            db.flush()

            almacen = Almacen(
                negocio_id=negocio.id,
                nombre="Principal",
                es_principal=True,
            )
            db.add(almacen)
            db.commit()
            db.refresh(negocio)

        existing = db.query(User).filter(
            User.email == admin_email,
            User.negocio_id == negocio.id,
        ).first()
        if existing:
            print(f"Ya existe el usuario {admin_email} (ID: {existing.id})")
            return

        admin = User(
            email=admin_email,
            password_hash=hash_password(admin_password),
            nombre=admin_nombre,
            negocio_id=negocio.id,
            rol=UserRole.SUPERADMIN.value,
            activo=True,
        )
        db.add(admin)
        db.commit()
        print(f"Superadmin creado para {negocio.nombre}: {admin_email}")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    create_first_admin()
