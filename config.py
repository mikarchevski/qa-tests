import os
from pathlib import Path
from dotenv import load_dotenv
import time
import random
import string

# Находим корень проекта (папку, где лежит этот файл)
BASE_DIR = Path(__file__).resolve().parent

# Загружаем переменные из .env
load_dotenv(BASE_DIR / ".env")

E2E_BYPASS_TOKEN: str = os.getenv("E2E_BYPASS_TOKEN", "")


class Config:
    """Централизованное хранилище всех настроек проекта"""

    # Учетные данные
    TEST_USERNAME: str = os.getenv("TEST_USERNAME", "default_user")
    TEST_PASSWORD: str = os.getenv("TEST_PASSWORD", "default_password")

    # URL стенда
    BASE_URL: str = os.getenv("BASE_URL", "http://127.0.0.1:5000")

    # Токены
    E2E_BYPASS_TOKEN: str = os.getenv("E2E_BYPASS_TOKEN", "")

    INVALID_PASSWORD: str = os.getenv("INVALID_PASSWORD", "wrong_pass")

    # Данные для регистрации
    REG_USERNAME: str = os.getenv("REG_USERNAME", "John")
    REG_PASSWORD: str = os.getenv("REG_PASSWORD", "111111")
    REG_INVITE_CODE: str = os.getenv("REG_INVITE_CODE", "testcode")
    DB_PATH: str = os.getenv("DB_PATH", str(BASE_DIR / "data" / "uploads.db"))

    @staticmethod
    def generate_username(length: int = None) -> str:
        """Генерирует уникальный логин
        - Для длины 4: "J" + 3 случайных символа (например, "Ja7b")
        - Для длины >4: "John" + случайные символы (например, "Johna7b25432")
        """
        if length is None:
            # Дефолтная длина: 12 символов
            timestamp_suffix = str(int(time.time()))[-4:]
            random_part = ''.join(random.choices(string.ascii_lowercase + string.digits, k=4))
            return f"John{random_part}{timestamp_suffix}"

        if not (4 <= length <= 15):
            raise ValueError("Длина логина должна быть от 4 до 15 символов")

        if length == 4:
            # Для минимальной длины: "J" + 3 случайных символа
            # Примеры: "Ja7b", "Jx9q", "Jm2p"
            random_part = ''.join(random.choices(string.ascii_lowercase + string.digits, k=3))
            return f"J{random_part}"

        # Для длины > 4: "John" + случайные символы
        remaining_length = length - 4  # 4 символа уже заняты "John"
        random_part = ''.join(random.choices(string.ascii_lowercase + string.digits, k=remaining_length))
        return f"John{random_part}"
