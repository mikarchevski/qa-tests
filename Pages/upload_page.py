from playwright.sync_api import Page, expect

from config import Config


class UploadPage:
    def __init__(self, page: Page):
        self.page = page
        self.side_title = page.get_by_test_id("sidebar-title")
        self.upload_input = page.get_by_test_id("file-input")
        self.upload_file_count = page.get_by_test_id("file-count")
        self.page_title = page.get_by_test_id("files-title")
        self.upload_folder_input = page.get_by_test_id("folder-input")
        self.upload_file_button = page.get_by_test_id("upload-file-btn")
        self.upload_folder_button = page.get_by_test_id("upload-folder-btn")
        self.file_container = page.get_by_test_id("files-list-container")
        self.upload_manager = page.get_by_test_id("upload-manager")
        self.manage_panel = page.get_by_test_id("action-bar-content")
        self.manage_panel_filename = page.get_by_test_id("action-file-name")
        self.delete_button = page.get_by_test_id("btn-delete")
        self.download_button = page.get_by_test_id("btn-download")
        self.copy_button = page.get_by_test_id("btn-copy-link")
        self.manage_panel_close_button = page.get_by_test_id("btn-close-bar")
        self.modal_window = page.get_by_test_id("modal-content")
        self.modal_window_confirm = page.get_by_test_id("confirm-delete-btn")
        self.modal_window_close = page.get_by_test_id("cancel-delete-btn")
        self.toast_message = page.get_by_test_id("toast-message")
        self.all_files_filter = page.get_by_test_id("filter-btn-all")
        self.img_files_filter = page.get_by_test_id("filter-btn-image")
        self.video_files_filter = page.get_by_test_id("filter-btn-video")
        self.new_files_filter = page.get_by_test_id("filter-btn-new")
        self.breadcrumbs = page.get_by_test_id("breadcrumbs")
        #Меню пользователя
        self.user_menu_wrapper = page.get_by_test_id("user-menu-wrapper")
        self.user_menu = page.get_by_test_id("user-dropdown")
        self.user_menu_uname = page.get_by_test_id("dropdown-username")
        self.user_menu_theme_toggle = page.get_by_test_id("theme-toggle-btn")
        self.user_menu_logout_btn = page.get_by_test_id("logout-link")
        self.user_menu_btn = page.get_by_test_id("user-menu-btn")

        #Меню сортировки
        self.sort_button = page.get_by_test_id("sort-dropdown-btn")
        self.sort_menu = page.get_by_test_id("sort-menu")
        self.sort_button_text = page.get_by_test_id("btn-sort-text")
        self.sort_option_label = page.get_by_test_id("sort-label")
        self.sort_by_date = page.get_by_test_id("sort-option-date")
        self.sort_by_name = page.get_by_test_id("sort-option-name")
        self.sort_by_size = page.get_by_test_id("sort-option-size")
        self.sort_by_type = page.get_by_test_id("sort-option-type")
        self.sort_divider = page.get_by_test_id("sort-divider")
        self.sort_order_label = page.get_by_test_id("sort-order-label")
        self.sort_order_desc = page.get_by_test_id("sort-order-desc")
        self.sort_order_asc = page.get_by_test_id("sort-order-asc")


    def open(self):
        self.page.goto(Config.BASE_URL)
        self.page.wait_for_load_state("networkidle")
        return self

    @property
    def all_filter_buttons(self):
        """Возвращает локатор всех кнопок фильтров сразу"""
        # Селектор ^= означает "начинается с"
        return self.page.locator("[data-testid^='filter-btn']")

    def upload_single_file(self, file_path: str):
        """
        Принудительная загрузка файла, обходящая ограничения кастомных UI-компонентов.
        """
        input_el = self.upload_input

        # 1. Делаем скрытый инпут видимым для браузера (снимаем hidden и display: none)
        input_el.evaluate("el => { el.style.display = 'block'; el.hidden = false; }")

        # 2. Вставляем файл
        input_el.set_input_files(file_path)



    def upload_multiple_files(self, file_paths: list[str]):
        """
        Загружает несколько файлов за один раз.
        Playwright принимает список путей, если инпут имеет атрибут 'multiple'.
        """
        # Передаем ВСЕ пути одним списком!
        self.upload_input.set_input_files(file_paths)

    def upload_folder(self, folder_path: str):
        self.upload_folder_input.set_input_files(folder_path)

    def delete_file_via_ui(self, file_name: str):
        # 1. Находим и кликаем по файлу (выделяем его)
        file_card = self.get_file_in_list(file_name)
        file_card.click()

        # 2. Нажимаем кнопку удаления
        self.delete_button.click()

        # 3. Ждем появления модального окна подтверждения
        expect(self.modal_window).to_be_visible()

        # 4. Подтверждаем удаление
        self.modal_window_confirm.click()

        # 5. Ждем, пока файл исчезнет из списка
        expect(file_card).not_to_be_visible()
        self.page.wait_for_timeout(300)

    def bulk_delete_file_via_ui(self, file_names: list[str]):
        for file_name in file_names:
            self.delete_file_via_ui(file_name)


    def copy_file_link(self, file_name: str):
        file_card = self.get_file_in_list(file_name)
        file_card.click()
        self.copy_button.click()

    def click_file(self, file_name: str):
        self.get_file_in_list(file_name).click()

    def upload_single_file_and_click(self, file_path: str):
        self.upload_single_file(file_path)
        self.click_file(file_path)

    def open_user_menu(self):
        self.user_menu_btn.click()
        expect(self.user_menu).to_be_visible()

    def get_current_theme(self) -> str:
        """Отладочный метод: показывает, что реально видит Playwright"""

        # 1. Печатаем открывающий тег HTML
        html_tag = self.page.locator("html").evaluate("el => el.outerHTML.split('>')[0] + '>'")

        # 2. Печатаем открывающий тег BODY (на всякий случай)
        body_tag = self.page.locator("body").evaluate("el => el.outerHTML.split('>')[0] + '>'")

        # 3. Пытаемся получить атрибут
        theme = self.page.evaluate("document.documentElement.getAttribute('data-theme')")
        return theme

        return theme

    def logout(self):
        self.open_user_menu()
        self.user_menu_logout_btn.click()
        expect(self.page).to_have_url(Config.BASE_URL + "/login")

    def open_sort_menu(self):
        self.sort_button.click()
        expect(self.sort_menu).to_be_visible()
    # === ЛОКАТОРЫ (тест сам решает, что проверять) ===

    def get_upload_widget(self, file_name: str):
        """Возвращает виджет загрузки для конкретного файла"""
        return self.page.locator(".upload-item").filter(has_text=file_name)

    def get_upload_status(self, file_name: str):
        """Возвращает статус внутри виджета конкретного файла"""
        return self.get_upload_widget(file_name).locator(".item-status")

    def get_file_in_list(self, file_name: str):
        """Возвращает карточку файла в общем списке"""
        return self.file_container.locator(f'[title="{file_name}"]')

    def get_files_in_list(self, file_names: list[str]):
        """Возвращает картчоки файлов в общем списке"""
        return self.file_container.locator(f'[title="{file_names[0]}"]')
