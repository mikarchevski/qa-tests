# tests/API/test_files.py
import pytest
import hashlib
import uuid
from playwright.sync_api import APIRequestContext
from config import Config


@pytest.mark.api
class TestFiles:
    """API-тесты для работы с файлами (без браузера)"""

    def test_api_health_check_main_page(self, api_request: APIRequestContext):
        """Сценарий: Главная страница доступна и отдаёт HTML"""
        response = api_request.get(Config.BASE_URL)
        assert response.status == 200, "Главная страница недоступна"
        assert "text/html" in response.headers.get("content-type", "")

    def test_api_files_requires_auth(self, api_request: APIRequestContext):
        """Сценарий: Запрос списка файлов без авторизации возвращает 401"""
        response = api_request.get(f"{Config.BASE_URL}/api/files")
        assert response.status == 401
        response_data = response.json()
        assert response_data["error"] is True
        assert response_data["message"] == "Требуется авторизация"

    def test_api_delete_non_existent_file(
        self, api_request: APIRequestContext, api_auth_headers
    ):
        """Сценарий: Удаление несуществующего файла возвращает 404"""
        fake_short_id = "fake_id_that_does_not_exist_123"
        response = api_request.delete(
            f"{Config.BASE_URL}/api/delete/{fake_short_id}",
            headers=api_auth_headers,
        )
        assert response.status == 404
        response_data = response.json()
        assert response_data["error"] is True
        assert response_data["message"] == "File not found"

    def test_api_upload_without_csrf_fails(
        self, api_request: APIRequestContext, temp_file, api_cleanup_files
    ):
        """Сценарий: Загрузка без CSRF-токена отклоняется"""
        file_hash = hashlib.sha256(temp_file.read_bytes()).hexdigest()
        with open(temp_file, "rb") as f:
            response = api_request.post(
                f"{Config.BASE_URL}/upload",
                multipart={
                    "file": {
                        "name": temp_file.name,
                        "mimeType": "text/plain",
                        "buffer": f.read(),
                    },
                    "hash": file_hash,
                    "folder_path": "",
                },
            )
        assert response.status == 400
        assert "CSRF token is missing" in response.text()

    def test_api_file_lifecycle(
        self,
        api_request: APIRequestContext,
        temp_file,
        api_cleanup_files,
        api_auth_headers,
    ):
        """Сценарий: Полный цикл жизни файла (Загрузка -> Проверка -> Удаление)"""
        file_hash = hashlib.sha256(temp_file.read_bytes()).hexdigest()

        # Загрузка
        with open(temp_file, "rb") as f:
            response = api_request.post(
                f"{Config.BASE_URL}/upload",
                headers=api_auth_headers,
                multipart={
                    "file": {
                        "name": temp_file.name,
                        "mimeType": "text/plain",
                        "buffer": f.read(),
                    },
                    "hash": file_hash,
                    "folder_path": "",
                },
            )
        assert response.ok, f"Загрузка не удалась: {response.status} - {response.text()}"
        short_id = response.json()["file_data"]["short_id"]

        # Проверка в списке
        list_response = api_request.get(
            f"{Config.BASE_URL}/api/files?per_page=20",
            headers=api_auth_headers,
        )
        assert list_response.ok
        files_data = list_response.json()["files"]
        assert any(f["short_id"] == short_id for f in files_data)

        # Удаление
        delete_response = api_request.delete(
            f"{Config.BASE_URL}/api/delete/{short_id}",
            headers=api_auth_headers,
        )
        assert delete_response.ok
        assert delete_response.json()["success"] is True

        # Проверка удаления
        list_response_after = api_request.get(
            f"{Config.BASE_URL}/api/files?per_page=20",
            headers=api_auth_headers,
        )
        files_after = list_response_after.json()["files"]
        assert not any(f["short_id"] == short_id for f in files_after)

    def test_api_download_file_integrity(
        self,
        api_request: APIRequestContext,
        temp_file,
        api_cleanup_files,
        api_auth_headers,
    ):
        """Сценарий: Скачанный файл идентичен оригиналу"""
        file_hash = hashlib.sha256(temp_file.read_bytes()).hexdigest()

        with open(temp_file, "rb") as f:
            upload_resp = api_request.post(
                f"{Config.BASE_URL}/upload",
                headers=api_auth_headers,
                multipart={
                    "file": {
                        "name": temp_file.name,
                        "mimeType": "text/plain",
                        "buffer": f.read(),
                    },
                    "hash": file_hash,
                    "folder_path": "",
                },
            )
        assert upload_resp.ok
        short_id = upload_resp.json()["file_data"]["short_id"]

        download_resp = api_request.get(
            f"{Config.BASE_URL}/d/{short_id}",
            headers=api_auth_headers,
        )
        assert download_resp.ok
        downloaded_hash = hashlib.sha256(download_resp.body()).hexdigest()
        assert downloaded_hash == file_hash

    def test_api_check_file_exists(
        self,
        api_request: APIRequestContext,
        temp_file,
        api_auth_headers,
        api_cleanup_files,
    ):
        """Сценарий: Эндпоинт /check определяет наличие файла по хэшу"""
        unique_content = f"Hello World {uuid.uuid4()}"
        temp_file.write_text(unique_content)
        file_hash = hashlib.sha256(temp_file.read_bytes()).hexdigest()

        # До загрузки
        check_before = api_request.get(
            f"{Config.BASE_URL}/check?hash={file_hash}",
            headers=api_auth_headers,
        )
        assert check_before.ok
        assert check_before.json()["exists"] is False

        # Загрузка
        with open(temp_file, "rb") as f:
            upload_resp = api_request.post(
                f"{Config.BASE_URL}/upload",
                headers=api_auth_headers,
                multipart={
                    "file": {
                        "name": temp_file.name,
                        "mimeType": "text/plain",
                        "buffer": f.read(),
                    },
                    "hash": file_hash,
                    "folder_path": "",
                },
            )
        assert upload_resp.ok

        # После загрузки
        check_after = api_request.get(
            f"{Config.BASE_URL}/check?hash={file_hash}",
            headers=api_auth_headers,
        )
        assert check_after.ok
        assert check_after.json()["exists"] is True
        assert check_after.json()["owned"] is True