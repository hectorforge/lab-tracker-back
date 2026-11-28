"""Implementación concreta del servicio Cloudinary inyectable."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.application.interfaces.cloudinary_service import AbstractCloudinaryService
from app.infrastructure.cloudinary import (
    delete_file,
    get_url,
    get_public_id_from_url,
    list_files,
    upload_file,
    upload_from_path,
)


class CloudinaryService(AbstractCloudinaryService):
    """Implementación del servicio Cloudinary usando el SDK oficial."""

    # Inyección de dependencias opcional: folder base por defecto
    DEFAULT_FOLDER: str = ""

    def upload_from_bytes(
        self,
        file_bytes: bytes,
        folder: str = "",
        public_id: Optional[str] = None,
        transformation: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, str]:
        """Sube un archivo desde bytes a Cloudinary.

        Returns un diccionario con 'url' (https://) y 'public_id'.
        """
        return upload_file(
            file_bytes=file_bytes,
            folder=folder or self.DEFAULT_FOLDER,
            public_id=public_id,
            overwrite=True,
            transformation=transformation or {},
        )

    def upload_from_path(
        self,
        file_path: str,
        folder: str = "",
        public_id: Optional[str] = None,
    ) -> Dict[str, str]:
        """Sube un archivo desde una ruta del sistema de archivos."""
        return upload_from_path(
            file_path=file_path,
            folder=folder or self.DEFAULT_FOLDER,
            public_id=public_id,
            overwrite=True,
        )

    def delete(self, public_id: str, type: str = "image") -> bool:
        """Elimina un archivo de Cloudinary por su public_id."""
        return delete_file(public_id=public_id, type=type)

    def get_url(
        self, public_id: str, transformation: Optional[Dict[str, Any]] = None
    ) -> str:
        """Genera una URL segura (https://) para un recurso en Cloudinary."""
        return get_url(public_id=public_id, transformation=transformation or {})

    def replace(
        self,
        file_bytes: bytes,
        public_id: str,
        folder: str = "",
        transformation: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, str]:
        """Reemplaza un archivo existente manteniendo el mismo public_id."""
        return replace_file(
            file_bytes=file_bytes,
            public_id=public_id,
            folder=folder or self.DEFAULT_FOLDER,
            overwrite=True,
            transformation=transformation or {},
        )

    def list_folder(
        self, folder: str = "", resource_type: str = "image"
    ) -> List[Dict[str, str]]:
        """Lista los archivos en una carpeta de Cloudinary."""
        return list_files(folder=folder, resource_type=resource_type)

    def extract_public_id(self, url: str) -> Optional[str]:
        """Extrae el public_id desde una URL de Cloudinary."""
        return get_public_id_from_url(url=url)