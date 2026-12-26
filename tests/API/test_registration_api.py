# Tests/API/test_registration_api.py
import pytest
import httpx
from config import Config


@pytest.mark.api
class TestUserRegistrationAPI:

    # ==========================================
    # ПОЗИТИВНЫЕ ТЕСТЫ (уже есть)
    # ==========================================
    @pytest.mark.parametrize(
        "username_length",
        [
            pytest.param(4, id="min_length_4"),
            pytest.param(8, id="middle_length_8"),
            pytest.param(10, id="middle_length_10"),
            pytest.param(14, id="near_max_length_14"),
            pytest.param(15, id="max_length_15"),
        ],
    )
    def test_create_user_with_valid_username(
        self,
        api_client: httpx.Client,
        cleanup_test_users,
        valid_invite_code: str,
        username_length: int,
    ):
        """Регистрация пользователя с валидным логином заданной длины"""
        unique_user = Config.generate_username(username_length)
        print(f"\n👤 Создаём пользователя: '{unique_user}' (длина={len(unique_user)})")

        resp = api_client.post(
            "/login",
            data={
                "username": unique_user,
                "password": Config.REG_PASSWORD,
                "password_confirm": Config.REG_PASSWORD,
                "invite_code": valid_invite_code,
                "register": "1",
                "csrf_token": api_client.csrf_token,
            },
        )

        assert resp.status_code == 302, (
            f"Ожидался 302, получен {resp.status_code}. Ответ: {resp.text[:300]}"
        )
        assert resp.headers.get("location") == "/"

    # ==========================================
    # НЕГАТИВНЫЕ ТЕСТЫ (новое)
    # ==========================================
    @pytest.mark.parametrize(
        "username, error_hint",
        [
            # --- Слишком короткие ---
            pytest.param("", "пустая строка", id="empty"),
            pytest.param("J", "1 символ", id="too_short_1"),
            pytest.param("Jo", "2 символа", id="too_short_2"),
            pytest.param("Joh", "3 символа", id="too_short_3"),

            # --- Слишком длинные ---
            pytest.param("Johna7b2c3d4e5f6g", "16 символов", id="too_long_16"),
            pytest.param("Johna7b2c3d4e5f6g7", "17 символов", id="too_long_17"),
            pytest.param("Johna7b2c3d4e5f6g7h8i9", "20 символов", id="too_long_20"),

            # --- Начинается не с буквы ---
            pytest.param("1John", "цифра в начале", id="starts_with_digit"),
            pytest.param("9999", "только цифры", id="all_digits"),
            pytest.param("_John", "подчёркивание в начале", id="starts_with_underscore"),
            pytest.param("-John", "дефис в начале", id="starts_with_dash"),
            pytest.param(".John", "точка в начале", id="starts_with_dot"),

            # --- Спецсимволы внутри ---
            pytest.param("John@name", "собака @", id="contains_@"),
            pytest.param("John name", "пробел", id="contains_space"),
            pytest.param("John-name", "дефис", id="contains_dash"),
            pytest.param("John_name", "подчёркивание", id="contains_underscore"),
            pytest.param("John.name", "точка", id="contains_dot"),
            pytest.param("John!name", "восклицательный знак", id="contains_!"),
            pytest.param("John#name", "решётка", id="contains_#"),
            pytest.param("John$name", "доллар", id="contains_$"),
            pytest.param("John%name", "процент", id="contains_%"),
            pytest.param("John^name", "крышка", id="contains_^"),
            pytest.param("John&name", "амперсанд", id="contains_&"),
            pytest.param("John*name", "звёздочка", id="contains_*"),
            pytest.param("John(name)", "скобки", id="contains_parens"),
            pytest.param("John=name", "равно", id="contains_="),
            pytest.param("John+name", "плюс", id="contains_+"),
            pytest.param("John[name]", "квадратные скобки", id="contains_brackets"),
            pytest.param("John{name}", "фигурные скобки", id="contains_braces"),
            pytest.param("John|name", "вертикальная черта", id="contains_pipe"),
            pytest.param("John\\name", "обратный слэш", id="contains_backslash"),
            pytest.param("John/name", "слэш", id="contains_slash"),
            pytest.param("John:name", "двоеточие", id="contains_colon"),
            pytest.param("John;name", "точка с запятой", id="contains_semicolon"),
            pytest.param('John"name', "двойная кавычка", id="contains_double_quote"),
            pytest.param("John'name", "одинарная кавычка", id="contains_single_quote"),
            pytest.param("John<name>", "угловые скобки", id="contains_angle_brackets"),
            pytest.param("John,name", "запятая", id="contains_comma"),
            pytest.param("John?name", "вопрос", id="contains_question"),
            pytest.param("John~name", "тильда", id="contains_tilde"),
            pytest.param("John`name", "обратный апостроф", id="contains_backtick"),
        ],
    )
    def test_reject_invalid_username(
        self,
        api_client: httpx.Client,
        username: str,
        error_hint: str,
    ):
        """
        Проверяет, что бэкенд отклоняет невалидные логины
        и возвращает понятное сообщение об ошибке.
        """
        print(f"\n❌ Проверяем отклонение: '{username}' ({error_hint})")

        resp = api_client.post(
            "/login",
            data={
                "username": username,
                "password": Config.REG_PASSWORD,
                "password_confirm": Config.REG_PASSWORD,
                "invite_code": "ANY_CODE",  # не важно — валидация логина идёт первой
                "register": "1",
                "csrf_token": api_client.csrf_token,
            },
        )

        # 1. Статус: НЕ редирект (пользователь не создан)
        assert resp.status_code == 200, (
            f"Username '{username}' ({error_hint}): ожидался 200, получен {resp.status_code}"
        )

        # 2. Нет редиректа на главную
        location = resp.headers.get("location", "")
        assert location != "/", (
            f"Username '{username}' ({error_hint}): "
            f"не должен редиректить на /, но получил Location={location}"
        )

        # 3. В HTML-ответе есть текст ошибки валидации
        expected_error = "Логин должен содержать от 4 до 15 символов"
        assert expected_error in resp.text, (
            f"Username '{username}' ({error_hint}): "
            f"ожидалась ошибка '{expected_error}' в ответе, "
            f"но её нет. Ответ: {resp.text[:500]}"
        )