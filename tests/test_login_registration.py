from playwright.sync_api import expect
from Pages.login_page import LoginPage
from config import Config
import random
import string
import pytest
import time
from playwright.sync_api import expect

class TestUserRegistration:
    #Отображение формы регистрации
    def test_open_reg_form(self, login_page: LoginPage):
        login_page.login_reg_link.click()
        expect(login_page.page.get_by_test_id("password-confirm-input")).to_be_visible()
        expect(login_page.page.get_by_test_id("invite-code-input")).to_be_visible()

        # Отправка пустой формы регистрации


    def test_empty_reg_form(self, login_page: LoginPage):
        login_page.login_reg_link.click()
        login_page.send_reg_form()
        expect(login_page.page.locator("#inviteCodeError")).to_be_visible()
        expect(login_page.page).to_have_url(Config.BASE_URL + "/login")



    @pytest.mark.parametrize(
        "invalid_username",
            [
                pytest.param("", id="empty"),
                pytest.param("a", id="1_char"),
                pytest.param("abc", id="3_chars"),
                pytest.param("1234", id="starts_with_digits"),
                pytest.param("1user", id="starts_with_digit"),
                pytest.param("_user", id="starts_with_underscore"),
                pytest.param(" user", id="starts_with_space"),
                pytest.param("user@name", id="contains_@"),
                pytest.param("user!name", id="contains_!"),
                pytest.param("user#name", id="contains_#"),
                pytest.param("user$name", id="contains_$"),
                pytest.param("user%name", id="contains_%"),
                pytest.param("user&name", id="contains_&"),
                pytest.param("user*name", id="contains_*"),
                pytest.param("user(name)", id="contains_()"),
                pytest.param("user+name", id="contains_+"),
                pytest.param("user=name", id="contains_="),
                pytest.param("user[name]", id="contains_[]"),
                pytest.param("user{name}", id="contains_{}"),
                pytest.param("user|name", id="contains_|"),
                pytest.param("user\\name", id="contains_\\"),
                pytest.param("user/name", id="contains_/"),
                pytest.param("user:name", id="contains_:"),
                pytest.param("user;name", id="contains_;"),
                pytest.param('user"name', id='contains_"'),
                pytest.param("user'name", id="contains_'"),
                pytest.param("user<name>", id="contains_<>"),
                pytest.param("user,name", id="contains_,"),
                pytest.param("user.name", id="contains_."),
                pytest.param("user?name", id="contains_?"),
                pytest.param("user~name", id="contains_~"),
                pytest.param("user`name", id="contains_`"),
                pytest.param("user^name", id="contains_^"),
                pytest.param("user name", id="contains_space"),
                pytest.param("user\tname", id="contains_tab"),
                pytest.param("ExtraLongUserNameForTest", id="extra_long_username_for_test"),
                pytest.param("UsrName16Letters", id="length_16_letters"),
            ],
        )
    def test_invalid_username_validation(
                self, login_page: LoginPage, valid_invite_code, invalid_username: str
        ):
            login_page.login_reg_link.click()
            login_page.fill_registration(
                invalid_username,
                Config.REG_PASSWORD,
                Config.REG_PASSWORD,
                valid_invite_code,
            )
            login_page.send_reg_form()

            # Ожидаем, что форма НЕ отправилась и осталась на странице регистрации
            expect(login_page.page).to_have_url(Config.BASE_URL + "/login")

            # Ожидаем, что появилась ошибка под полем логина
            expect(login_page.login_error_message).to_be_visible()

    @pytest.mark.parametrize(
        "username_length",
        [
            pytest.param(4, id="min_length_4_John"),
            pytest.param(10, id="middle_length_10"),
            pytest.param(14, id="near_max_length_14"),
            pytest.param(15, id="max_length_15"),
        ],
    )
    def test_new_user_register(self, login_page: LoginPage, valid_invite_code, username_length: int):
        """Регистрация пользователя с логином разной длины (все начинаются с "John")"""

        # Генерируем логин нужной длины, начинающийся с "John"
        unique_user = Config.generate_username(username_length)

        login_page.login_reg_link.click()
        login_page.fill_registration(unique_user, Config.REG_PASSWORD, Config.REG_PASSWORD, valid_invite_code)
        login_page.send_reg_form()
        expect(login_page.page).to_have_url(Config.BASE_URL + "/")

    # Подсказки об ошибках скрываются при заполнении новыми данными
    def test_hide_validation_errors(self, login_page: LoginPage, valid_invite_code):
        login_page.login_reg_link.click()
        login_page.send_reg_form()
        expect(login_page.page.locator("#inviteCodeError")).to_be_visible()
        login_page.fill_registration(Config.REG_USERNAME, Config.REG_PASSWORD, Config.REG_PASSWORD, valid_invite_code)
        expect(login_page.page.locator("#inviteCodeError")).not_to_be_visible()

        # Показ сообщение об ошибках над формой регистрации


    def test_show_error_message(self, login_page: LoginPage):
        login_page.login_reg_link.click()
        login_page.fill_registration(Config.REG_USERNAME, Config.REG_PASSWORD, Config.REG_PASSWORD, "test12")
        login_page.send_reg_form()
        expect(login_page.error_message).to_be_visible()
        login_page.login_reg_link.click()
        expect(login_page.error_message).not_to_be_visible()


class TestUserLogin:
    # Простой вход на сайт с валидными данными
    def test_success_login(self, login_page: LoginPage):
        login_page.fill_login(Config.TEST_USERNAME, Config.TEST_PASSWORD)
        login_page.send_login_form()
        expect(login_page.page).to_have_url(Config.BASE_URL + "/")


    # Вход с невалидным паролем
    def test_error_login(self, login_page: LoginPage):
        login_page.fill_login(Config.TEST_USERNAME, Config.INVALID_PASSWORD)
        login_page.send_login_form()
        expect(login_page.page).to_have_url(Config.BASE_URL + "/login")


    # Отправка пустой формы входа
    def test_empty_form(self, login_page: LoginPage):
        login_page.fill_login("", "")
        login_page.send_login_form()
        expect(login_page.page.locator("#usernameError")).to_be_visible()
        expect(login_page.page.locator("#passwordError")).to_be_visible()


    # Скрытие ошибок под полями после изменения значения полей
    def test_refill_form(self, login_page: LoginPage):
        login_page.fill_login("", "")
        login_page.send_login_form()
        expect(login_page.page.locator("#usernameError")).to_be_visible()
        login_page.fill_login(Config.TEST_USERNAME, Config.TEST_PASSWORD)
        login_page.send_login_form()
        expect(login_page.page.locator("#usernameError")).not_to_be_visible()
        expect(login_page.page).to_have_url(Config.BASE_URL + "/")


    # Переключение на регистрацию и обратно
    def test_open_reg_and_login(self, login_page: LoginPage):
        login_page.login_reg_link.click()
        expect(login_page.page.get_by_test_id("password-confirm-input")).to_be_visible()
        login_page.login_reg_link.click()
        expect(login_page.page.get_by_test_id("password-confirm-input")).not_to_be_visible()