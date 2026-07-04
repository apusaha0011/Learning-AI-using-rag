from .file_handler import FileHandler
from .helpers import get_file_extension, is_supported_filetype

# Backward compatibility
save_upload_file = FileHandler.save_upload_file
