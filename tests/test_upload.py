import os
import pytest
from playwright.sync_api import expect

from Pages.login_page import LoginPage
from Pages.upload_page import UploadPage
from config import Config
from pathlib import Path

from conftest import upload_page

def test_check_page_title(upload_page: UploadPage):
    upload_page.open()
    expect(upload_page.side_title).to_be_visible()
    expect(upload_page.side_title).to_contain_text("Диск")

def test_empty_page(upload_page: UploadPage):
    upload_page.open()
    expect(upload_page.file_container).to_contain_text("Здесь пока пусто")

def test_sorting_menu(upload_page: UploadPage):
    upload_page.open()
    expect(upload_page.sort_button).to_be_visible()

def test_show_sorting_menu(upload_page: UploadPage):
    upload_page.open()
    upload_page.open_sort_menu()

def test_sorting_menu_iscontain_labels(upload_page: UploadPage):
    upload_page.open()
    upload_page.open_sort_menu()
    expect(upload_page.sort_option_label).to_be_visible()
    expect(upload_page.sort_order_label).to_be_visible()

def test_save_sort_options(upload_page: UploadPage):
    upload_page.open()
    upload_page.open_sort_menu()
    upload_page.sort_by_type.click()
    upload_page.file_container.click()
    expect(upload_page.sort_button_text).to_contain_text("Типу")
    expect(upload_page.sort_by_type).to_have_class("sort-option active")

def test_save_sorting_order(upload_page: UploadPage):
    upload_page.open()
    upload_page.open_sort_menu()
    upload_page.sort_order_desc.click()
    expect(upload_page.sort_button_text).to_contain_text("убыванию")
    upload_page.open_sort_menu()
    expect(upload_page.sort_order_desc).to_have_class("sort-order-btn active")

# загрузка файла
def test_successful_file_upload(upload_page: UploadPage, temp_file: Path, cleanup_uploaded_files):
    upload_page.open()
    upload_page.upload_single_file(str(temp_file))
    # Проверяем статус в виджете загрузки
    status = upload_page.get_upload_status("test_automation_file.txt")
    expect(status).to_contain_text("Готово")
    # Проверяем, что файл появился в общем списке
    file_card = upload_page.get_file_in_list("test_automation_file.txt")
    expect(file_card).to_be_visible()

def test_change_file_counter(upload_page: UploadPage, temp_file: Path, cleanup_uploaded_files):
    upload_page.open()
    upload_page.upload_single_file(str(temp_file))
    expect(upload_page.upload_file_count).to_contain_text("1")

@pytest.mark.skip(reason="BUG: нет дата-тест-ид")
def test_breadcrumbs_isavailable(upload_page: UploadPage):
    upload_page.open()

def test_title_isavailable(upload_page: UploadPage):
    upload_page.open()
    expect(upload_page.page_title).to_be_visible()

def test_filter_button_isavailable(upload_page: UploadPage):
    upload_page.open()
    expect(upload_page.all_filter_buttons).to_have_count(4)

# повторная загрузка уже загруженного файла
def test_re_upload_file(upload_page: UploadPage, temp_file: Path, cleanup_uploaded_files):
    upload_page.page.wait_for_load_state("networkidle")
    file_name = "test_automation_file.txt"

    # 1. ПЕРВАЯ ЗАГРУЗКА
    upload_page.upload_single_file(str(temp_file))

    # Ждем, пока первая загрузка точно завершится
    status_first = upload_page.get_upload_status(file_name)
    expect(status_first).to_contain_text("Готово")
    #
    # # 2. ВТОРАЯ ЗАГРУЗКА (того же самого файла)
    upload_page.upload_single_file(str(temp_file))
    status_second = upload_page.get_upload_status(file_name).first
    expect(status_second).to_contain_text("уже загружен")


# Загрузка нескольких файлов
def test_upload_multiple_files(
        upload_page: UploadPage,
        temp_files: list[Path],
        cleanup_uploaded_files
):
    """Сценарий: загрузка нескольких файлов одновременно"""
    upload_page.page.wait_for_load_state("networkidle")

    # 1. Загружаем все 3 файла за один раз
    upload_page.upload_multiple_files([str(p) for p in temp_files])

    # 2. Проверяем, что каждый файл появился в виджете загрузки
    for file_path in temp_files:
        file_name = file_path.name
        status = upload_page.get_upload_status(file_name)
        expect(status).to_contain_text("Готово")


# Загрузка каталога
def test_upload_folder(upload_page: UploadPage, temp_folder: Path, cleanup_uploaded_files):
    upload_page.page.wait_for_load_state("networkidle")
    upload_page.upload_folder(str(temp_folder))
    status = upload_page.get_upload_status(temp_folder.name)
    expect(status).to_contain_text("Готово")
    folder_exist = upload_page.get_file_in_list(str(temp_folder.name))
    expect(folder_exist).to_be_visible()

# Загрузка изображения видео и проверка фильтрации файлов на странице
def test_upload_img(upload_page: UploadPage, test_image: Path, test_video: Path, cleanup_uploaded_files):
    upload_page.page.wait_for_load_state("networkidle")
    # 1. Загружаем изображение и текстовый файл
    upload_page.upload_multiple_files([str(test_image),str(test_video)])

    # 2. Ждем, пока оба файла появятся в списке
    expect(upload_page.get_file_in_list(test_image.name)).to_be_visible()
    expect(upload_page.get_file_in_list(test_video.name)).to_be_visible()

    # 3. Включаем фильтр "Фото"
    upload_page.img_files_filter.click()

    # 4. Проверяем: изображение видно, текстовый файл скрыт
    expect(upload_page.get_file_in_list(test_image.name)).to_be_visible()
    expect(upload_page.get_file_in_list(test_video.name)).not_to_be_visible()

    upload_page.video_files_filter.click()

    expect(upload_page.get_file_in_list(test_video.name)).to_be_visible()
    expect(upload_page.get_file_in_list(test_image.name)).not_to_be_visible()

# Сценарий: проверка факта скачивания файла
def test_download_file(upload_page: UploadPage, temp_file: Path, cleanup_uploaded_files):
    upload_page.page.wait_for_load_state("networkidle")

    file_name = temp_file.name

    # 1. Загружаем файл
    upload_page.upload_single_file(str(temp_file))
    expect(upload_page.get_file_in_list(file_name)).to_be_visible()

    # 2. Кликаем по файлу (выделяем его, чтобы появилась кнопка скачивания)
    upload_page.get_file_in_list(file_name).click()

    # 3. Перехватываем событие скачивания
    with upload_page.page.expect_download() as download_info:
        upload_page.download_button.click()

    # 4. Проверяем факт скачивания
    download = download_info.value
    assert download.suggested_filename == file_name
    assert download.failure() is None

#Копирование ссылки на файл
def test_copy_link(upload_page: UploadPage, temp_file: Path, cleanup_uploaded_files):
    upload_page.page.wait_for_load_state("networkidle")
    file_name = temp_file.name
    upload_page.upload_single_file(str(temp_file))
    expect(upload_page.get_file_in_list(file_name)).to_be_visible()
    upload_page.copy_file_link(temp_file.name)
    expect(upload_page.toast_message).to_be_visible()

def test_reload_page(upload_page: UploadPage, temp_file: Path, cleanup_uploaded_files):
    upload_page.open()
    upload_page.upload_single_file(str(temp_file))
    expect(upload_page.get_file_in_list(temp_file.name)).to_be_visible()
    upload_page.page.reload()
    expect(upload_page.get_file_in_list(temp_file.name)).to_be_visible()


def test_relogin(login_page: LoginPage, upload_page: UploadPage, temp_file: Path, cleanup_uploaded_files):
    print("\n🔍 [TEST] === НАЧАЛО ТЕСТА ===")

    # Шаг 1: Открываем страницу загрузки
    upload_page.open()
    print(f"🔍 [TEST] Открыта страница: {upload_page.page.url}")

    # Проверяем состояние ДО загрузки
    files_before = upload_page.page.evaluate("""
                                             () => Array.from(document.querySelectorAll('.file-card[data-short-id]'))
                                                 .map(el => ({
                                                     name: el.getAttribute('data-file-name'),
                                                     id: el.getAttribute('data-short-id')
                                                 }))
                                             """)
    print(f"🔍 [TEST] Файлов в DOM ДО загрузки: {len(files_before)}")

    # Шаг 2: Загружаем файл
    upload_page.upload_single_file(str(temp_file))
    print(f"🔍 [TEST] Файл загружен: {temp_file.name}")

    # Проверяем состояние ПОСЛЕ загрузки
    files_after_upload = upload_page.page.evaluate("""
                                                   () => Array.from(document.querySelectorAll('.file-card[data-short-id]'))
                                                       .map(el => ({
                                                           name: el.getAttribute('data-file-name'),
                                                           id: el.getAttribute('data-short-id')
                                                       }))
                                                   """)
    print(f"🔍 [TEST] Файлов в DOM ПОСЛЕ загрузки: {len(files_after_upload)}")
    print(f"🔍 [TEST] Файлы: {files_after_upload}")

    expect(upload_page.get_file_in_list(temp_file.name)).to_be_visible()
    print("✅ [TEST] Файл виден в UI")

    # Шаг 3: Logout
    upload_page.logout()
    print(f"🔍 [TEST] После logout URL: {upload_page.page.url}")

    # Шаг 4: Login
    login_page.fill_login(Config.TEST_USERNAME, Config.TEST_PASSWORD)
    login_page.send_login_form()
    expect(login_page.page).to_have_url(Config.BASE_URL + "/")
    print(f"🔍 [TEST] После login URL: {login_page.page.url}")

    # Проверяем состояние СРАЗУ после login
    files_after_login = upload_page.page.evaluate("""
                                                  () => Array.from(document.querySelectorAll('.file-card[data-short-id]'))
                                                      .map(el => ({
                                                          name: el.getAttribute('data-file-name'),
                                                          id: el.getAttribute('data-short-id')
                                                      }))
                                                  """)
    print(f"🔍 [TEST] Файлов в DOM СРАЗУ после login: {len(files_after_login)}")

    # Шаг 5: Возвращаемся на страницу загрузки
    upload_page.open()
    print(f"🔍 [TEST] После upload_page.open() URL: {upload_page.page.url}")

    # Проверяем состояние ПОСЛЕ повторного открытия
    files_after_reopen = upload_page.page.evaluate("""
                                                   () => Array.from(document.querySelectorAll('.file-card[data-short-id]'))
                                                       .map(el => ({
                                                           name: el.getAttribute('data-file-name'),
                                                           id: el.getAttribute('data-short-id')
                                                       }))
                                                   """)
    print(f"🔍 [TEST] Файлов в DOM ПОСЛЕ повторного открытия: {len(files_after_reopen)}")
    print(f"🔍 [TEST] Файлы: {files_after_reopen}")

    expect(upload_page.get_file_in_list(temp_file.name)).to_be_visible()
    print("✅ [TEST] Файл снова виден в UI")

    print("\n🔍 [TEST] === КОНЕЦ ТЕСТА ===")
    print(f"🔍 [TEST] Финальный URL: {upload_page.page.url}")