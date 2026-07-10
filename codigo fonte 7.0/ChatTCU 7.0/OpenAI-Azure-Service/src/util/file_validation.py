import os
from typing import List

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile

app = FastAPI()


async def upload_files(
    files: List[UploadFile] = File(...),
    valid_extensions: List[str] = Depends(lambda: []),
    max_size_mb: int = Depends(lambda: 10),
):
    validator = FileValidator(
        valid_extensions=valid_extensions, max_size_mb=max_size_mb
    )

    for file in files:
        validator.validate_file(file)


class FileValidator:
    def __init__(self, valid_extensions: List[str], max_size_mb: int):
        self.valid_extensions = [ext.lower() for ext in valid_extensions]
        self.max_size_bytes = max_size_mb * 1024 * 1024

    def validate_file(self, file: UploadFile):
        ext = os.path.splitext(file.filename)[-1].lower()

        if self.valid_extensions and ext not in self.valid_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"A extensão '{ext}' não é permitida. Extensões válidas: {self.valid_extensions}",
            )

        file.file.seek(0, os.SEEK_END)
        file_size = file.file.tell()
        file.file.seek(0)

        if self.max_size_bytes and file_size > self.max_size_bytes:
            raise HTTPException(
                status_code=400,
                detail=f"O arquivo '{file.filename}' excede o tamanho máximo permitido de {self.max_size_bytes // (1024 * 1024)} MB.",
            )
