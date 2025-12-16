from __future__ import annotations

import uvicorn

from app.api import app


def main() -> None:
    """
    Entry point for running the FastAPI service locally.
    Designed so orchestrators (e.g., Trigger.dev) can also import `app`.
    """
    uvicorn.run(app, host="0.0.0.0", port=8000)


if __name__ == "__main__":
    main()


