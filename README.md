# GevelBot

Dual-bot system(User + Admin) built with:

- **Aiogram 3**: Asynchronous Telegram bot framework.
- **SQLAlchemy + Aiosqlite**: Database ORM and async driver.

## Setup

### Local Development

1. Install dependencies:

    ```bash
    uv sync
    ```

    or

    ```bash
    poetry install
    ```

2. Configure `config.json` based on `config.json.example`.
3. Run:

    ```bash
    uv run main.py
    ```

### Production (Docker)

1. Create `.env` with variables from `docker-compose.yml`
2. Build and run:

    ```bash
    docker-compose up -d --build
    ```
