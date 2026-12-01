import os
import json
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"
SETTINGS_FILE = BASE_DIR / "runtime_settings.json"

if ENV_FILE.exists():
    load_dotenv(ENV_FILE)

class Settings:
    PROJECT_NAME: str = "AsistIA — TEINCO"
    VERSION: str = "1.0.0"
    DESCRIPTION: str = "Asistente Conversacional con IA Generativa y RAG para divisiones de TEINCO"
    
    # Base de datos (SQLite por defecto para portabilidad inmediata, compatible con PostgreSQL)
    DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'asistia.db'}")
    
    # Motor de IA por defecto: "local_rag" (sin costo), "openai", o "gemini"
    AI_PROVIDER: str = os.getenv("AI_PROVIDER", "local_rag")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    
    # Orígenes permitidos en CORS
    CORS_ORIGINS: list = ["*"]
    
    def __init__(self):
        self.load_runtime_settings()

    def _apply_updates_in_memory(self, data: dict):
        if "AI_PROVIDER" in data and data["AI_PROVIDER"]:
            self.AI_PROVIDER = data["AI_PROVIDER"]
        if "OPENAI_API_KEY" in data and data["OPENAI_API_KEY"]:
            self.OPENAI_API_KEY = data["OPENAI_API_KEY"]
        if "GEMINI_API_KEY" in data and data["GEMINI_API_KEY"]:
            self.GEMINI_API_KEY = data["GEMINI_API_KEY"]
        if "OPENAI_MODEL" in data and data["OPENAI_MODEL"]:
            self.OPENAI_MODEL = data["OPENAI_MODEL"]
        if "GEMINI_MODEL" in data and data["GEMINI_MODEL"]:
            # Migrar modelos retirados de Gemini automáticamente
            model_val = data["GEMINI_MODEL"]
            if model_val == "gemini-1.5-flash":
                model_val = "gemini-2.5-flash"
            self.GEMINI_MODEL = model_val
        
    def load_runtime_settings(self):
        """Carga ajustes modificados desde archivo local (respaldo)."""
        if SETTINGS_FILE.exists():
            try:
                with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self._apply_updates_in_memory(data)
            except Exception as e:
                print(f"Error cargando runtime_settings: {e}")

    def load_from_db(self, db):
        """Carga la configuración persistida en PostgreSQL/Supabase."""
        try:
            from .models import SystemSetting
            rows = db.query(SystemSetting).all()
            if rows:
                data = {r.key: r.value for r in rows}
                self._apply_updates_in_memory(data)
        except Exception as e:
            print(f"[SETTINGS WARN] No se pudo leer system_settings desde BD: {e}")

    def save_to_db(self, db, updates: dict):
        """Guarda ajustes de forma permanente en PostgreSQL/Supabase y en memoria."""
        try:
            from .models import SystemSetting
            for key, val in updates.items():
                if val is None:
                    continue
                existing = db.query(SystemSetting).filter_by(key=key).first()
                if existing:
                    existing.value = str(val)
                else:
                    db.add(SystemSetting(key=key, value=str(val)))
            db.commit()
        except Exception as e:
            db.rollback()
            print(f"[SETTINGS WARN] Error guardando system_settings en BD: {e}")
        self._apply_updates_in_memory(updates)
        self.save_runtime_settings(updates)
                
    def save_runtime_settings(self, updates: dict):
        """Guarda ajustes en archivo local como respaldo."""
        current = {}
        if SETTINGS_FILE.exists():
            try:
                with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                    current = json.load(f)
            except Exception:
                current = {}
        current.update(updates)
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(current, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[SETTINGS WARN] Error escribiendo runtime_settings.json: {e}")
        self._apply_updates_in_memory(current)

settings = Settings()
