import unittest

from src.domain.component_config import ComponentConfig
from src.infrastructure.lang_graph.dto.command_dtos import ComponentConfigRequestDTO


class ComponentConfigTests(unittest.TestCase):
    def fromDtoCreatesComponentConfigWithValidData(self):
        dto = ComponentConfigRequestDTO(
            chat_id="123",
            agent_id="agent_1",
            component_name="component_x",
            thread_id="thread_1",
            content_data=[{"key": "value"}],
        )
        autor = "user_1"
        component = ComponentConfig.from_dto(dto, autor)
        self.assertEqual(component.chat_id, "123")
        self.assertEqual(component.agent_id, "agent_1")
        self.assertEqual(component.component_name, "component_x")
        self.assertEqual(component.thread_id, "thread_1")
        self.assertEqual(component.content_data, [{"key": "value"}])
        self.assertEqual(component.autor, "user_1")

    def fromDtoHandlesEmptyContentData(self):
        dto = ComponentConfigRequestDTO(
            chat_id="123",
            agent_id="agent_1",
            component_name="component_x",
            thread_id="thread_1",
            content_data=[],
        )
        autor = "user_1"
        component = ComponentConfig.from_dto(dto, autor)
        self.assertEqual(component.content_data, [])

    def fromDtoHandlesMissingCreatedAt(self):
        dto = ComponentConfigRequestDTO(
            chat_id="123",
            agent_id="agent_1",
            component_name="component_x",
            thread_id="thread_1",
            content_data=[{"key": "value"}],
        )
        autor = "user_1"
        component = ComponentConfig.from_dto(dto, autor)
        self.assertIsNone(component.created_at)

    def test_from_dto_creates_component_config_with_all_fields(self):
        dto = ComponentConfigRequestDTO(
            chat_id="123",
            agent_id="agent_1",
            component_name="component_x",
            thread_id="thread_1",
            content_data=[{"key": "value"}],
        )
        autor = "user_1"
        component = ComponentConfig.from_dto(dto, autor)

        # Verifica todos os campos, incluindo created_at
        self.assertEqual(component.chat_id, "123")
        self.assertEqual(component.agent_id, "agent_1")
        self.assertEqual(component.component_name, "component_x")
        self.assertEqual(component.thread_id, "thread_1")
        self.assertEqual(component.content_data, [{"key": "value"}])
        self.assertEqual(component.autor, "user_1")
        self.assertIsNone(component.created_at)  # created_at deve ser None por padrão
