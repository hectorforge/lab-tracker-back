"""Interfaz para el servicio de Cloudinary."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Dict, List, Optional

from app.infrastructure.cloudinary import (
    delete_file,
    get_url,
    get_public_id_from_url,
    list_files,
    upload_file,
    upload_from_path,
)


class AbstractCloudinaryService(ABC):
    """Contrato para operaciones de Cloudinary (subida, eliminación, URLs)."""

    @abstractmethod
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
        pass

    @abstractmethod
    def upload_from_path(
        self,
        file_path: str,
        folder: str = "",
        public_id: Optional[str] = None,
    ) -> Dict[str, str]:
        """Sube un archivo desde una ruta del sistema de archivos."""
        pass

    @abstractmethod
    def delete(self, public_id: str, type: str = "image") -> bool:
        """Elimina un archivo de Cloudinary por su public_id."""
        pass

    @abstractmethod
    def get_url(
        self, public_id: str, transformation: Optional[Dict[str, Any]] = None
    ) -> str:
        """Genera una URL segura (https://) para un recurso en Cloudinary."""
        pass

    @abstractmethod
    def replace(
        self,
        file_bytes: bytes,
        public_id: str,
        folder: str = "",
        transformation: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, str]:
        """Reemplaza un archivo existente manteniendo el mismo public_id."""
        pass

    @abstractmethod
    def list_folder(
        self, folder: str = "", resource_type: str = "image"
    ) -> List[Dict[str, str]]:
        """Lista los archivos en una carpeta de Cloudinary."""
        pass

    @abstractmethod
    def extract_public_id(self, url: str) -> Optional[str]:
        """Extrae el public_id desde una URL de Cloudinary."""
        pass