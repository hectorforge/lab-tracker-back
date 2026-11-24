from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Session, delete, select

from app.api.pagination import Pagina, ParametrosPaginacion
from app.domain.entities import RefreshToken
from app.domain.repositories import AbstractRefreshTokenRepository
from app.infrastructure.repositories.base_repository import BaseRepository


class RefreshTokenRepository(BaseRepository[RefreshToken], AbstractRefreshTokenRepository):
    def __init__(self, session: Session):
        super().__init__(RefreshToken, session)

    def obtener_por_jti(self, jti: str) -> Optional[RefreshToken]:
        statement = select(RefreshToken).where(RefreshToken.jti == jti)
        return self.session.exec(statement).first()

    def revocar(self, jti: str) -> None:
        token = self.obtener_por_jti(jti)
        if token and not token.esta_revocado():
            token.revocado_en = datetime.now(timezone.utc)
            self.session.add(token)
            self.session.commit()

    def revocar_todos_por_usuario(self, usuario_id: int) -> None:
        statement = select(RefreshToken).where(
            RefreshToken.usuario_id == usuario_id,
            RefreshToken.revocado_en.is_(None),
        )
        for token in self.session.exec(statement).all():
            token.revocado_en = datetime.now(timezone.utc)
            self.session.add(token)
        self.session.commit()

    def eliminar_expirados(self, antes_de: datetime) -> int:
        statement = delete(RefreshToken).where(
            RefreshToken.expires_at < antes_de
        )
        resultado = self.session.exec(statement)
        self.session.commit()
        return resultado.rowcount or 0
