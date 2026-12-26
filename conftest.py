import pytest
from playwright.sync_api import Page, expect
from Pages.login_page import LoginPage
import pytest
import sqlite3
import uuid
import os
import re
import httpx
from datetime import datetime
from pathlib import Path
from PIL import Image
import requests
import imageio.v3 as iio
import numpy as np
from moviepy.editor import ColorClip

from Pages.upload_page import UploadPage
from config import Config

from dotenv import load_dotenv

load_dotenv()


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    """
    Глобально добавляет заголовок X-E2E-Bypass-Token ко всем запросам браузера.
    Бэкенд видит этот токен и полностью отключает rate limiting для этих запросов.
    """
    args = dict(browser_context_args)
    args["accept_downloads"] = True  # поддержка скачивания файлов
    # Берем токен из окружения (или из Config.E2E_BYPASS_TOKEN)
    bypass_token = os.getenv("E2E_BYPASS_TOKEN", "my_super_secret_local_token_123")

    # Добавляем заголовок к существующим
    extra_headers = args.get("extra_http_headers", {})
    extra_headers["X-E2E-Bypass-Token"] = bypass_token
    args["extra_http_headers"] = extra_headers

    return args


# фикстура залогиненной страницы
@pytest.fixture
def authenticated_page(login_page: LoginPage):
    login_page.fill_login(Config.TEST_USERNAME, Config.TEST_PASSWORD)
    login_page.send_login_form()
    expect(login_page.page).to_have_url(Config.BASE_URL + "/")
    return login_page.page


@pytest.fixture
def login_page(page: Page) -> LoginPage:
    """
    Фикстура: создает объект LoginPage и открывает страницу логина.
    Используется во всех тестах, где нужен вход на сайт.
    """
    lp = LoginPage(page)
    lp.goto()
    return lp


# фикстура страницы загрузки
@pytest.fixture
def upload_page(authenticated_page) -> UploadPage:
    return UploadPage(authenticated_page)


# @pytest.fixture
# def valid_invite_code():
#     """
#     Фикстура: создает валидный инвайт-код в БД для тестов
#     """
#     code = f"TEST_{uuid.uuid4().hex[:8].upper()}"
#     created_at = datetime.now().isoformat()
#
#     # Подключаемся к БД
#     conn = sqlite3.connect(Config.DB_PATH)
#     cursor = conn.cursor()
#
#     try:
#         # Это позволяет вставить код, не создавая предварительно запись в admin_users.
#         cursor.execute("PRAGMA foreign_keys = OFF")
#
#         # Вставляем инвайт-код. created_by=1 (условный админ), is_active=1 (активен)
#         cursor.execute('''
#                        INSERT INTO invite_codes (code, created_by, created_at, is_active)
#                        VALUES (?, ?, ?, ?)
#                        ''', (code, 1, created_at, 1))
#         conn.commit()
#
#         # Отдаем сгенерированный код прямо в тест
#         yield code
#
#     finally:
#         conn.close()


# фикстура создания одного временного файла
@pytest.fixture
def temp_file(tmp_path):
    file_path = tmp_path / "test_automation_file.txt"
    file_path.write_text("Hello World")
    yield file_path.absolute()


@pytest.fixture
def temp_files(tmp_path):
    """
    Фикстура: создает N временных файлов и возвращает список путей.
    """
    file_names = ["test_image.png", "test_document.txt", "test_data.csv"]
    paths = []

    for name in file_names:
        file_path = tmp_path / name
        file_path.write_text(f"Контент файла {name}")
        paths.append(file_path.absolute())

    yield paths
    # Очистка не нужна — tmp_path удалит всё сам


@pytest.fixture
def temp_folder(tmp_path):
    test_folder = tmp_path / "test_folder"
    test_folder.mkdir()
    (test_folder / "test_file.txt").write_text("Hello World")
    (test_folder / "test_document.txt").write_text("Hello World")
    yield test_folder


@pytest.fixture(scope="function")
def cleanup_uploaded_files(authenticated_page: Page, api_auth_headers: dict):
    """
    Автоматически удаляет ТОЛЬКО те файлы и папки, которые были загружены во время теста.
    Использует дельта-подход для максимальной безопасности и скорости.
    """
    page = authenticated_page

    # 1. Собираем short_id файлов, которые УЖЕ были на странице ДО теста
    existing_file_ids = set(page.evaluate("""
                                          () => Array.from(document.querySelectorAll('.file-card[data-short-id]'))
                                              .map(el => el.getAttribute('data-short-id'))
                                          """))

    # 2. Собираем пути папок, которые УЖЕ были на странице ДО теста
    existing_folder_paths = set(page.evaluate("""
                                              () => Array.from(document.querySelectorAll('.file-card[data-folder-path]'))
                                                  .map(el => el.getAttribute('data-folder-path'))
                                              """))

    # 🔥 Здесь выполняется сам тест
    yield

    # 3-5. (Код сбора new_file_ids и new_folder_paths остаётся без изменений)
    current_file_ids = set(page.evaluate("""
                                         () => Array.from(document.querySelectorAll('.file-card[data-short-id]'))
                                             .map(el => el.getAttribute('data-short-id'))
                                         """))
    current_folder_paths = set(page.evaluate("""
                                             () => Array.from(document.querySelectorAll('.file-card[data-folder-path]'))
                                                 .map(el => el.getAttribute('data-folder-path'))
                                             """))
    new_file_ids = current_file_ids - existing_file_ids
    new_folder_paths = current_folder_paths - existing_folder_paths

    if not new_file_ids and not new_folder_paths:
        print("\n✨ [CLEANUP] Новых файлов и папок не обнаружено, очистка не требуется")
        return

    # 6. 🔥 ИСПОЛЬЗУЕМ ГОТОВУЮ ФИКСТУРУ ВМЕСТО ДУБЛИРОВАНИЯ
    headers = {"Content-Type": "application/json"}
    headers.update(api_auth_headers)  # Добавляем CSRF-токен из фикстуры

    print(f"\n🔑 [CLEANUP] CSRF-токен добавлен из фикстуры")
    # 7. Удаляем новые файлы
    if new_file_ids:
        print(f"\n🧹 [CLEANUP] Удаляю {len(new_file_ids)} тестовых файлов...")
        for short_id in new_file_ids:
            try:
                response = page.request.delete(
                    f"{Config.BASE_URL}/api/delete/{short_id}",
                    headers=headers
                )
                if response.ok:
                    print(f"  ✅ Удалён файл: {short_id}")
            except Exception as e:
                print(f"  ❌ Ошибка удаления {short_id}: {e}")

    # 8. Удаляем новые папки
    if new_folder_paths:
        print(f"\n🧹 [CLEANUP] Удаляю {len(new_folder_paths)} тестовых папок...")
        for folder_path in new_folder_paths:
            try:
                response = page.request.post(
                    f"{Config.BASE_URL}/api/delete/bulk",
                    headers=headers,
                    data={"folder_path": folder_path}
                )
                if response.ok:
                    print(f"  ✅ Удалена папка: {folder_path}")
            except Exception as e:
                print(f"  ❌ Ошибка удаления папки {folder_path}: {e}")


import pytest

import pytest


@pytest.fixture(scope="function")
def api_cleanup_files(upload_page):
    """
    Тотальная очистка файлов через браузерный fetch.
    Гарантированно использует актуальные cookies и CSRF-токен текущей сессии.
    """
    yield  # === ЗДЕСЬ ВЫПОЛНЯЕТСЯ ТЕЛО ТЕСТА ===

    # === TEARDOWN (ОЧИСТКА) ===
    active_page = upload_page.page

    # 1. Переходим на главную, чтобы убедиться, что сессия активна и cookies свежи
    active_page.goto(f"{Config.BASE_URL}/")

    # 2. Получаем список всех файлов ПРЯМО из браузера (гарантия отправки cookies)
    files_response = active_page.evaluate("""async () => {
        const res = await fetch('/api/files?per_page=100');
        return res.ok ? await res.json() : {files: []};
    }""")

    all_files = files_response.get("files", [])

    if not all_files:
        print("✅ [CLEANUP] Аккаунт чист, удалять нечего.")
        return

    all_file_ids = [f["short_id"] for f in all_files]
    print(f"🗑️ [CLEANUP] Найдено файлов для тотального удаления: {len(all_file_ids)}")

    # 3. Выполняем удаление ПРЯМО из контекста браузера
    delete_result = active_page.evaluate("""async (ids) => {
        // Вспомогательная функция для чтения cookie из браузера
        const getCookie = (name) => {
            const value = `; ${document.cookie}`;
            const parts = value.split(`; ${name}=`);
            if (parts.length === 2) return parts.pop().split(';').shift();
        };

        const csrfToken = getCookie('csrf_token');

        const res = await fetch('/api/delete/bulk', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken || ''
            },
            body: JSON.stringify({short_ids: ids})
        });

        return {
            ok: res.ok,
            status: res.status,
            text: await res.text()
        };
    }""", all_file_ids)

    # 4. Проверяем результат
    if delete_result['ok']:
        print(f"✅ [CLEANUP] Успешно удалено файлов: {len(all_file_ids)}")
    else:
        print(f"❌ [CLEANUP] Ошибка удаления: {delete_result['status']} - {delete_result['text']}")

#Создание временной картинки
@pytest.fixture
def test_image(tmp_path: Path):
    img = Image.new('RGB', (100,100), color='red')
    import_path = tmp_path / 'image.png'
    img.save(import_path)
    yield import_path

#Создание видео
@pytest.fixture
def test_video(tmp_path: Path) -> Path:
    """
    Фикстура: создает тестовое видео MP4 длительностью 1 секунда.
    Видео — красный квадрат 100x100 пикселей.
    """
    video_path = tmp_path / "test_video.mp4"
    
    # Создаем красное видео 100x100 пикселей, длительностью 1 секунда
    clip = ColorClip(size=(100, 100), color=(255, 0, 0), duration=1)
    
    # Записываем в файл (без звука, без логов)
    clip.write_videofile(
        str(video_path),
        fps=30,
        codec='libx264',
        audio=False,
        logger=None
    )
    
    clip.close()
    
    yield video_path

@pytest.fixture
def api_request(authenticated_page: Page):
    """
    Возвращает объект Playwright Request с уже авторизованным контекстом.
    Позволяет делать API-запросы так, как будто их делает залогиненный пользователь.
    """
    return authenticated_page.request


@pytest.fixture
def api_auth_headers(authenticated_page: Page) -> dict:
    """
    Возвращает словарь заголовков с CSRF-токеном для API-запросов.
    Автоматически извлекает токен из кук авторизованной сессии.
    """
    cookies = authenticated_page.context.cookies()
    csrf_cookie = next((c for c in cookies if c["name"] == "csrf_token"), None)

    headers = {}
    if csrf_cookie:
        headers["X-CSRFToken"] = csrf_cookie["value"]

    return headers


def get_env_var(var_name: str) -> str:
    """Безопасное получение переменной окружения"""
    value = os.getenv(var_name)
    if not value:
        raise ValueError(
            f"Переменная '{var_name}' не установлена. "
            f"Добавь в .env (локально) или GitHub Secrets (CI)."
        )
    return value


@pytest.fixture(scope="session")
def admin_session():
    """
    Создаёт сессию администратора ОДИН раз за весь прогон тестов.
    Переиспользуется всеми тестами для создания инвайтов.
    """
    base_url = get_env_var("ADMIN_URL").rstrip('/')
    admin_username = get_env_var("TEST_ADMIN_USERNAME")
    admin_password = get_env_var("TEST_ADMIN_PASSWORD")

    session = requests.Session()

    # Получаем CSRF-токен
    login_page = session.get(f"{base_url}/admin/login", timeout=10)
    login_page.raise_for_status()

    csrf_match = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', login_page.text)
    if not csrf_match:
        raise Exception("CSRF-токен не найден на странице логина")

    csrf_token = csrf_match.group(1)

    # Логинимся ОДИН раз
    login_response = session.post(
        f"{base_url}/admin/login",
        data={
            'username': admin_username,
            'password': admin_password,
            'csrf_token': csrf_token
        },
        allow_redirects=True,
        timeout=10
    )

    if '/admin/dashboard' not in login_response.url:
        raise Exception(
            f"Не удалось войти как админ. URL: {login_response.url}. "
            f"Проверь TEST_ADMIN_USERNAME и TEST_ADMIN_PASSWORD."
        )

    print("✅ Админ залогинен (сессия создана)")
    yield session

    print("🔒 Сессия админа завершена")


@pytest.fixture(scope="function")
def valid_invite_code(admin_session):
    """
    Создаёт уникальный инвайт-код для каждого теста.
    Передаёт CSRF-токен в заголовке X-CSRFToken (требование Flask-WTF для JSON).
    """
    base_url = get_env_var("ADMIN_URL").rstrip('/')

    # Шаг 1: Получаем свежий CSRF-токен со страницы инвайтов
    page_response = admin_session.get(f"{base_url}/admin/invites", timeout=10)
    page_response.raise_for_status()

    csrf_match = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page_response.text)
    if not csrf_match:
        # Попробуем альтернативный паттерн (иногда токен в начале строки)
        csrf_match = re.search(r'id="csrf_token"[^>]*value="([^"]+)"', page_response.text)

    if not csrf_match:
        raise Exception(
            "Не удалось получить CSRF-токен со страницы /admin/invites. "
            "Проверь, что админ залогинен и страница доступна."
        )

    csrf_token = csrf_match.group(1)
    print(f"🔑 Получен CSRF-токен: {csrf_token[:20]}...")

    # Шаг 2: Генерируем уникальный код
    code = f"TEST_{uuid.uuid4().hex[:8].upper()}"

    # Шаг 3: Создаём инвайт через JSON API с CSRF-токеном в заголовке
    create_response = admin_session.post(
        f"{base_url}/api/admin/invites",
        json={'code': code},
        headers={
            'Content-Type': 'application/json',
            'X-CSRFToken': csrf_token  # <-- КЛЮЧЕВАЯ СТРОКА
        },
        timeout=10
    )

    # Отладочный вывод — покажет точную причину, если что-то пойдёт не так
    if create_response.status_code != 201:
        print(f"❌ ОШИБКА СЕРВЕРА: Статус {create_response.status_code}")
        print(f"❌ ТЕЛО ОТВЕТА: {create_response.text}")
        print(f"❌ URL: {create_response.url}")

    create_response.raise_for_status()

    result = create_response.json()
    if not result.get('success'):
        raise Exception(f"Не удалось создать инвайт: {result.get('error')}")

    print(f"✅ Создан инвайт: {code}")
    yield code

    # Опционально: удаляем код после теста (если нужно)
    # Для этого нужно получить ID кода через GET /api/admin/invites
    # и вызвать DELETE /api/admin/invites/{id}


@pytest.fixture
def cleanup_test_users():
    """
    Фикстура для удаления тестовых пользователей из БД.
    Удаляет всех пользователей, чьё имя начинается с "John" или "J".

    Использование:
        def test_something(cleanup_test_users):
            # Тест будет работать с чистой БД
            ...
    """
    # Удаляем ДО теста, чтобы гарантировать отсутствие коллизий
    try:
        conn = sqlite3.connect(Config.DB_PATH)
        cursor = conn.cursor()

        # Удаляем всех тестовых пользователей (начинаются с "John" или "J")
        cursor.execute("DELETE FROM users WHERE username LIKE 'John%' OR username LIKE 'J____'")
        conn.commit()

        print(f"🧹 Очищены тестовые пользователи из БД")

        yield  # Выполняем тест

        # Можно добавить очистку ПОСЛЕ теста, если нужно
        cursor.execute("DELETE FROM users WHERE username LIKE 'John%' OR username LIKE 'J____'")
        conn.commit()

        conn.close()
    except Exception as e:
        print(f"⚠️ Не удалось очистить БД: {e}")
        yield  # Всё равно выполняем тест


@pytest.fixture
def api_client():
    """
    HTTP-клиент для API-тестов с обходом rate limiting.
    """
    # Получаем токен из переменных окружения (CI) или конфига
    bypass_token = os.environ.get("E2E_BYPASS_TOKEN") or getattr(Config, "E2E_BYPASS_TOKEN", None)

    headers = {}
    if bypass_token:
        headers["X-E2E-Bypass-Token"] = bypass_token
        print(f"🔑 E2E bypass token установлен")

    with httpx.Client(
            base_url=Config.BASE_URL,
            follow_redirects=False,
            timeout=10.0,
            headers=headers,  # ← передаём токен во всех запросах
    ) as client:
        # GET страницы логина
        resp = client.get("/login")
        resp.raise_for_status()

        # Извлекаем csrf_token
        match = re.search(r'name="csrf_token"\s+value="([^"]+)"', resp.text)
        client.csrf_token = match.group(1) if match else resp.cookies.get("csrf_token")

        yield client