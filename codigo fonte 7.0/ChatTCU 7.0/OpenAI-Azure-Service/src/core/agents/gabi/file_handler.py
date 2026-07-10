from typing import Optional

from src.infrastructure.realtimeaudio.util_realtime import Bcolors


class FileHandler:
    @classmethod
    async def name_file(
        cls,
        original_blob_name: str,
        description: str,
        chat_id: Optional[str] = None,
        extension: str = ".txt",
    ) -> str:
        item_filename = original_blob_name.split(".")[0]
        item_filename += f"-{description}"

        if chat_id:
            item_filename += f"-chat-{chat_id}"
        item_filename += f"{extension}"

        Bcolors.print_bold_blue(f"File name: {item_filename}")

        return item_filename
