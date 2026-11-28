"""Configuración y utilidades para Cloudinary."""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

import cloudinary
import cloudinary.uploader
import cloudinary.api as cloudinary_api

# ---------------------------------------------------------------------------
# Configuración desde variables de entorno (inyectadas por .env / Docker)
# ---------------------------------------------------------------------------
CLOUDINARY_CLOUD_NAME = os.getenv("CLOUDINARY_CLOUD_NAME", "zz5ofv5t")
CLOUDINARY_API_KEY = os.getenv("CLOUDINARY_API_KEY", "463745138823429")
CLOUDINARY_API_SECRET = os.getenv("CLOUDINARY_API_SECRET", "JWP1kSiW7W0LHpjsl_II-jnr0YI")

cloudinary.config(
    cloud_name=CLOUDINARY_CLOUD_NAME,
    api_key=CLOUDINARY_API_KEY,
    api_secret=CLOUDINARY_API_SECRET,
    secure=True,  # Forzar URLs https://
)


# ---------------------------------------------------------------------------
# Operaciones de alto nivel
# ---------------------------------------------------------------------------

def upload_file(
    file_bytes: bytes,
    folder: str = "",
    public_id: Optional[str] = None,
    overwrite: bool = True,
    transformation: Optional[Dict[str, Any]] = None,
) -> Dict[str, str]:
    """Sube un archivo a Cloudinary.

    Args:
        file_bytes: Contenido binario del archivo.
        folder: Carpeta destino en Cloudinary (ej. "equipos/", "usuarios/").
        public_id: ID público personalizado (si es None, se genera automáticamente).
        overwrite: Si True, sustituye el archivo si ya existe.
        transformation: Diccionario de transformación de Cloudinary.

    Returns:
        Diccionario con 'url' y 'public_id' del recurso subido.
    """
    params: Dict[str, Any] = {
        "folder": folder,
        "overwrite": overwrite,
        "secure": True,
    }
    if public_id is not None:
        params["public_id"] = public_id
    if transformation:
        params.update(transformation)

    result = cloudinary.uploader.upload(file_bytes, **params)
    return {"url": result["secure_url"], "public_id": result["public_id"]}


def upload_from_path(
    file_path: str,
    folder: str = "",
    public_id: Optional[str] = None,
    overwrite: bool = True,
) -> Dict[str, str]:
    """Sube un archivo desde una ruta del sistema de archivos.

    Args:
        file_path: Ruta local del archivo.
        folder: Carpeta destino en Cloudinary.
        public_id: ID público personalizado.
        overwrite: Si True, sustituye si ya existe.

    Returns:
        Diccionario con 'url' y 'public_id'.
    """
    params: Dict[str, Any] = {
        "folder": folder,
        "overwrite": overwrite,
        "secure": True,
    }
    if public_id is not None:
        params["public_id"] = public_id

    result = cloudinary.uploader.upload(file_path, **params)
    return {"url": result["secure_url"], "public_id": result["public_id"]}


def delete_file(public_id: str, type: str = "image") -> bool:
    """Elimina un archivo de Cloudinary.

    Args:
        public_id: ID público del recurso a eliminar.
        type: Tipo de recurso ("image", "video", "raw", etc.).

    Returns:
        True si la eliminación fue exitosa.
    """
    result = cloudinary.uploader.destroy(public_id, type=type)
    return result.get("result") == "ok"


def get_url(public_id: str, transformation: Optional[Dict[str, Any]] = None) -> str:
    """Genera la URL de un archivo en Cloudinary.

    Args:
        public_id: ID público del recurso.
        transformation: Transformación opcional (resize, crop, etc.).

    Returns:
        URL segura (https://) del recurso.
    """
    params: Dict[str, Any] = {}
    if transformation:
        params.update(transformation)
    return cloudinary.uploader.build_url(public_id, **params)


def replace_file(
    file_bytes: bytes,
    public_id: str,
    folder: str = "",
    overwrite: bool = True,
    transformation: Optional[Dict[str, Any]] = None,
) -> Dict[str, str]:
    """Reemplaza un archivo existente en Cloudinary manteniendo el mismo public_id.

    Args:
        file_bytes: Nuevo contenido binario.
        public_id: ID público del recurso a reemplazar.
        folder: Carpeta destino.
        overwrite: Si True, sustituye el archivo.
        transformation: Transformación opcional.

    Returns:
        Diccionario con 'url' y 'public_id' del recurso actualizado.
    """
    params: Dict[str, Any] = {
        "folder": folder,
        "overwrite": overwrite,
        "secure": True,
    }
    if public_id is not None:
        params["public_id"] = public_id
    if transformation:
        params.update(transformation)

    result = cloudinary.uploader.upload(file_bytes, **params, type="upload")
    return {"url": result["secure_url"], "public_id": result["public_id"]}


def get_public_id_from_url(url: str) -> Optional[str]:
    """Intenta extraer el public_id desde una URL de Cloudinary.

    Args:
        url: URL de Cloudinary.

    Returns:
        public_id si se puede extraer, None en otro caso.
    """
    # Cloudinary URLs tienen el formato:
    # https://res.cloudinary.com/{cloud_name}/image/upload/{folder}/...
    # o https://res.cloudinary.com/{cloud_name}/{resource_type}/upload/{folder}/...
    try:
        # Normalizar la URL
        url = url.rstrip("/")
        # Buscar el patrón después de /upload/
        if "/upload/" in url:
            return url.split("/upload/")[1].split("/")[0]
        # Alternativamente, buscar después de /raw/ o /auth/
        return None
    except (AttributeError, IndexError):
        return None


def list_files(
    folder: str = "",
    resource_type: str = "image",
    max_results: int = 500,
) -> List[Dict[str, str]]:
    """Lista archivos en una carpeta de Cloudinary.

    Args:
        folder: Carpeta a listar (vacío para raiz).
        resource_type: Tipo de recurso ("image", "video", "raw").
        max_results: Máximo de resultados a devolver.

    Returns:
        Lista de diccionarios con 'url' y 'public_id'.
    """
    result: List[Dict[str, str]] = []
    shift = 0
    while True:
        resp = cloudinary_api.resources(
            resource_type=resource_type,
            prefix=folder,
            max_results=max_results,
            start_index=shift,
        )
        for item in resp.get("resources", []):
            result.append(
                {
                    "url": item.get("secure_url", ""),
                    "public_id": item.get("public_id", ""),
                }
            )
        if len(resp.get("resources", [])) < max_results:
            break
        shift += max_results
    return result