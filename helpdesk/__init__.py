"""A small bank help desk agent that shows how LLM observability works."""
from pathlib import Path

from dotenv import load_dotenv

# Every step reads your settings from the .env file next to README.md.
load_dotenv(Path(__file__).resolve().parent.parent / ".env")
