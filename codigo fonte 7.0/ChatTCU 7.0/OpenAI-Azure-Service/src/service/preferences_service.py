import logging
from datetime import datetime, timezone
from typing import Any, Dict

from src.infrastructure.mongo.preferences_mongo import PreferencesMongo

logger = logging.getLogger(__name__)


class PreferencesService:
    def __init__(self):
        # Usar a classe diretamente
        self.preferences_mongo = PreferencesMongo

    def _get_default_preferences(self, user_id: str) -> Dict[str, Any]:
        """Retorna as preferências padrão para um usuário"""
        return {
            "user_id": user_id,
            "theme": "light",
            "llm_padrao": "GPT-4o",
            "language": "pt-BR",
            "notifications": True,
            "viu_onboarding": False,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

    async def get_user_preferences(self, user_id: str) -> Dict[str, Any]:
        try:
            # Buscar preferências existentes
            document = await self.preferences_mongo.find_user_preferences(user_id)
            defaults = self._get_default_preferences(user_id)

            if document:
                result = {**defaults, **document}
                logger.info(f"Preferências encontradas para {user_id}")
                return result
            else:
                # Criar documento default na primeira consulta
                await self.preferences_mongo.insert_user_preferences(defaults)
                logger.info(f"Preferências padrão criadas para {user_id}")
                return defaults

        except Exception as e:
            logger.error(e)
            return self._get_default_preferences(user_id)

    async def update_user_preferences(
        self, user_id: str, updates: Dict[str, Any]
    ) -> bool:
        """Atualiza preferências específicas do usuário"""
        try:
            return await self.preferences_mongo.upsert_user_preferences(
                user_id, updates
            )
        except Exception as e:
            logger.error(e)
            return False

    # Métodos específicos para tema
    async def get_user_theme(self, user_id: str) -> str:
        """Busca apenas o tema do usuário"""
        try:
            preferences = await self.get_user_preferences(user_id)
            theme = preferences.get("theme", "light")
            logger.info(f"Tema encontrado para {user_id}: {theme}")
            return theme
        except Exception as e:
            logger.error(e)
            return "light"

    async def save_user_theme(self, user_id: str, theme: str) -> bool:
        """Atualiza apenas o tema do usuário"""
        try:
            return await self.update_user_preferences(user_id, {"theme": theme})
        except Exception as e:
            logger.error(e)
            return False

    # Métodos específicos para outras preferências
    async def update_language(self, user_id: str, language: str) -> bool:
        """Atualiza apenas o idioma do usuário"""
        return await self.update_user_preferences(user_id, {"language": language})

    async def update_notifications(self, user_id: str, notifications: bool) -> bool:
        """Atualiza apenas as configurações de notificação"""
        return await self.update_user_preferences(
            user_id, {"notifications": notifications}
        )

    async def check_user_preferences_exist(self, user_id: str) -> bool:
        """Verifica se o usuário já possui preferências"""
        try:
            return await self.preferences_mongo.verificar_preferencias_existem(user_id)
        except Exception as e:
            logger.error(e)
            return False

    async def delete_user_preferences(self, user_id: str) -> bool:
        """Remove as preferências do usuário"""
        try:
            return await self.preferences_mongo.delete_user_preferences(user_id)
        except Exception as e:
            logger.error(e)
            return False


def get_preferences_service() -> PreferencesService:
    """Factory function para obter instância do PreferencesService"""
    return PreferencesService()
