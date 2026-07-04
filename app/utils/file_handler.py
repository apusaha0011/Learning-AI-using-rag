
# Basic FileHandler class for file operations
import os
from fastapi import UploadFile

class FileHandler:
    @staticmethod
    def save_upload_file(upload_file: UploadFile, destination: str) -> str:
        os.makedirs(os.path.dirname(destination), exist_ok=True)
        with open(destination, "wb") as buffer:
            buffer.write(upload_file.file.read())
        return destination

    @staticmethod
    def file_exists(file_path: str) -> bool:
        return os.path.isfile(file_path)

    @staticmethod
    def get_file_size(file_path: str) -> int:
        if os.path.isfile(file_path):
            return os.path.getsize(file_path)
        return 0
