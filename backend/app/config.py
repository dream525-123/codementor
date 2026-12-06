"""全局配置:从 backend/.env 读取,未配置 Key 时自动降级为 Mock 模式。"""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Settings:
    def __init__(self) -> None:
        self.llm_base_url: str = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        self.llm_api_key: str = os.getenv("LLM_API_KEY", "").strip()
        self.llm_model: str = os.getenv("LLM_MODEL", "gpt-4o-mini").strip()
        # 双评模型:留空时 API 模式用同模型+更高温度,Mock 模式用规则口径 B
        self.llm_model2: str = os.getenv("LLM_MODEL2", "").strip()
        self.llm_timeout: float = float(os.getenv("LLM_TIMEOUT", "120"))
        self.db_path: str = str(BASE_DIR / "majian.db")
        self.max_code_chars: int = 60_000
        # 教师口令:配置后删除类/建作业接口需携带 X-Teacher-Token;不配置则本地开放
        self.teacher_token: str = os.getenv("TEACHER_TOKEN", "").strip()

    @property
    def use_mock(self) -> bool:
        """未配置 API Key 时使用内置 Mock 评审器。"""
        return not self.llm_api_key


settings = Settings()
