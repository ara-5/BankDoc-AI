from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Override any value with an environment variable, e.g. INTAKE_MODEL=llama3.1:8b."""

    model_config = SettingsConfigDict(env_prefix="INTAKE_", env_file=".env", extra="ignore")

    ollama_url: str = "http://localhost:11434"
    model: str = "llama3.2:3b"
    llm_timeout_s: float = 180

    max_upload_bytes: int = 10 * 1024 * 1024
    max_pages: int = 5
    max_pixels: int = 40_000_000
    # Ollama silently drops the start of a prompt that overflows its context, so
    # longer documents are refused instead of being half-read.
    max_text_chars: int = 12_000

    min_ocr_confidence: float = 0.80
    # English text recogniser from models/: keeps the spaces between words, which
    # RapidOCR's default recogniser leaves out. See models/README.md.
    ocr_english_model: bool = True


settings = Settings()
