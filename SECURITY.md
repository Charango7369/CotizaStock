# Política de Seguridad — CotizaStock

## Gestión de Secretos y Credenciales

1. **Variables de entorno (`.env`):**
   - Ningún archivo `.env`, `.env.production` o llave criptográfica (`.pem`, `.key`, `*credentials*.json`) debe subirse al repositorio.
   - Usa únicamente `backend/.env.example` y `frontend/.env.example` como plantillas sin valores sensibles.
   - En producción (Railway / Cloudflare), inyecta `DATABASE_URL`, `SECRET_KEY`, `ALLOWED_ORIGINS` y `VITE_API_URL` desde el panel de variables cifradas del proveedor.

2. **Base de Datos y Respaldos:**
   - Este repositorio está completamente aislado de otras instancias en producción.
   - Los volcados `*.sql`, `*.dump`, `*.sqlite*` y hojas `*.xlsx` / `*.csv` de clientes están bloqueados por `.gitignore` y `.dockerignore`.

3. **Aislamiento Multi-Tenant:**
   - Todas las consultas y mutaciones de inventario, ventas, cartera, archivos media y proformas `.odt` validan pertenencia estricta a `negocio_id` extraído del token JWT autenticado.

4. **Imágenes Docker:**
   - `backend/.dockerignore` excluye `.env`, `.venv`, suites de pruebas y volcados locales durante el `docker build`.

## Reporte de Vulnerabilidades

Si detectas un problema de seguridad, no abras un Issue público con detalles explotables; repórtalo de forma privada al administrador del repositorio (`Charango7369`).
