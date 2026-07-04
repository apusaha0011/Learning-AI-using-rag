# Auto-Reload Development Server Script
# This script runs the server with auto-reload enabled

& .\studypal_env\Scripts\python.exe -m uvicorn content_generation_api:app --host 10.10.7.82 --port 8001 --reload --reload-dir app --reload-dir .

# --reload: Auto-reload on code changes
# --reload-dir app: Watch app/ folder
# --reload-dir .: Watch root folder (content_generation_api.py)

# When you save ANY .py file, server automatically restarts!
