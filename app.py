"""Entry point for hosts that run app.py (fps.ms and other Pterodactyl panels). Same as main.py."""
import uvicorn

from main import app
from app.config import settings

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=settings.port, access_log=False)
