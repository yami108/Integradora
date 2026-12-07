import mimetypes
import os
import uuid
import requests

SUPABASE_URL = "https://fwnurkyrtxonztarqfyn.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImZ3bnVya3lydHhvbnp0YXJxZnluIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc5NjQzMjY5MCwiZXhwIjoyMTEyMDA4NjkwfQ.IY2LEu0AuwN75uKVZgs9cSoN1slnB-ckIg7rQ_TORM8"
BUCKET = "expedientes-personal"


def subir_pdf_supabase(ruta_local: str | None) -> str | None:
    ruta = (ruta_local or "").strip()
    if not ruta or ruta.startswith("http"):
        return ruta or None

    ext = os.path.splitext(ruta)[1].lower() or ".pdf"
    content_type = mimetypes.guess_type(ruta)[0] or "application/octet-stream"
    nombre_unico = f"{uuid.uuid4().hex}{ext}"

    url_subida = f"{SUPABASE_URL}/storage/v1/object/{BUCKET}/{nombre_unico}"
    headers = {
        "apikey": SUPABASE_KEY.strip(),
        "Authorization": f"Bearer {SUPABASE_KEY.strip()}",
        "Content-Type": content_type,
        "x-upsert": "true",
    }
    with open(ruta, "rb") as f:
        resp = requests.post(url_subida, headers=headers, data=f.read(), timeout=30)

    if not resp.ok:
        raise ValueError(f"Error de Supabase Storage ({resp.status_code}): {resp.text}")

    return f"{SUPABASE_URL}/storage/v1/object/public/{BUCKET}/{nombre_unico}"


def eliminar_pdf_supabase(url_publica: str | None) -> None:
    url = (url_publica or "").strip()
    prefijo = f"{SUPABASE_URL}/storage/v1/object/public/{BUCKET}/"
    if not url.startswith(prefijo):
        return

    nombre_archivo = url[len(prefijo):]
    if not nombre_archivo:
        return

    url_borrado = f"{SUPABASE_URL}/storage/v1/object/{BUCKET}/{nombre_archivo}"
    headers = {
        "apikey": SUPABASE_KEY.strip(),
        "Authorization": f"Bearer {SUPABASE_KEY.strip()}",
    }
    try:
        requests.delete(url_borrado, headers=headers, timeout=15)
    except Exception:
        pass