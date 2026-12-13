from selenium.webdriver.common.by import By

from helpers import (
    PASSWORD,
    add_task,
    create_and_login,
    login,
    logout,
    register,
    task_items,
    unique_user,
    url,
    wait_url_contains,
    wait_visible,
)


def test_01_login_page_title_and_heading(driver):
    driver.get(url("/login"))
    assert "Login" in driver.title
    assert driver.find_element(By.TAG_NAME, "h1").text == "Login"


def test_02_register_page_has_form_fields(driver):
    driver.get(url("/register"))
    assert driver.find_element(By.ID, "username").is_displayed()
    assert driver.find_element(By.ID, "password").is_displayed()
    assert driver.find_element(By.ID, "register-btn").is_displayed()


def test_03_register_new_user_shows_success(driver):
    register(driver, unique_user())
    wait_url_contains(driver, "/login")
    msg = wait_visible(driver, (By.ID, "flash-success"))
    assert "Account created" in msg.text


def test_04_register_duplicate_username_shows_error(driver):
    username = unique_user()
    register(driver, username)
    wait_url_contains(driver, "/login")
    register(driver, username)
    msg = wait_visible(driver, (By.ID, "flash-error"))
    assert "already taken" in msg.text


def test_05_register_with_empty_fields_is_blocked(driver):
    driver.get(url("/register"))
    driver.find_element(By.ID, "register-btn").click()
    assert driver.current_url.endswith("/register")
    assert driver.find_elements(By.ID, "flash-success") == []


def test_06_login_valid_user_shows_tasks_page(driver):
    username = create_and_login(driver)
    assert driver.find_element(By.TAG_NAME, "h1").text == "My Tasks"
    assert username in driver.find_element(By.ID, "welcome").text


def test_07_login_wrong_password_shows_error(driver):
    username = unique_user()
    register(driver, username)
    wait_url_contains(driver, "/login")
    login(driver, username, "wrong-password")
    msg = wait_visible(driver, (By.ID, "flash-error"))
    assert "Invalid" in msg.text


def test_08_login_unknown_user_shows_error(driver):
    login(driver, unique_user(), PASSWORD)
    msg = wait_visible(driver, (By.ID, "flash-error"))
    assert "Invalid" in msg.text


def test_09_tasks_page_requires_login(driver):
    driver.get(url("/tasks"))
    wait_url_contains(driver, "/login")
    assert driver.find_element(By.TAG_NAME, "h1").text == "Login"


def test_10_add_task_appears_in_list(driver):
    create_and_login(driver)
    add_task(driver, "Read chapter 4", course="CSC418")
    item = task_items(driver)[0]
    assert "Read chapter 4" in item.text
    assert "CSC418" in item.text


def test_11_add_task_with_empty_title_is_blocked(driver):
    create_and_login(driver)
    driver.find_element(By.ID, "add-btn").click()
    assert task_items(driver) == []
    assert driver.find_element(By.ID, "empty-msg").is_displayed()


def test_12_open_task_count_updates(driver):
    create_and_login(driver)
    add_task(driver, "Task A")
    add_task(driver, "Task B")
    assert driver.find_element(By.ID, "task-count").text == "2"


def test_13_mark_task_done(driver):
    create_and_login(driver)
    add_task(driver, "Finish report")
    driver.find_element(By.CSS_SELECTOR, "#task-list li .done-btn").click()
    item = wait_visible(driver, (By.CSS_SELECTOR, "#task-list li.done"))
    assert "Finish report" in item.text
    assert driver.find_element(By.ID, "task-count").text == "0"


def test_14_delete_task_removes_it(driver):
    create_and_login(driver)
    add_task(driver, "Temporary task")
    driver.find_element(By.CSS_SELECTOR, "#task-list li .delete-btn").click()
    empty = wait_visible(driver, (By.ID, "empty-msg"))
    assert "No tasks yet" in empty.text
    assert task_items(driver) == []


def test_15_task_priority_is_saved(driver):
    create_and_login(driver)
    add_task(driver, "Urgent assignment", priority="high")
    badge = driver.find_element(By.CSS_SELECTOR, "#task-list li .badge")
    assert badge.text == "high"


def test_16_tasks_are_private_between_users(driver):
    create_and_login(driver)
    secret = "secret-" + unique_user()
    add_task(driver, secret)
    logout(driver)
    create_and_login(driver)
    assert secret not in driver.page_source
    assert driver.find_element(By.ID, "empty-msg").is_displayed()


def test_17_logout_returns_to_login(driver):
    create_and_login(driver)
    logout(driver)
    assert driver.find_element(By.TAG_NAME, "h1").text == "Login"
    driver.get(url("/tasks"))
    wait_url_contains(driver, "/login")


def test_18_tasks_persist_after_relogin(driver):
    username = create_and_login(driver)
    add_task(driver, "Persistent task")
    logout(driver)
    login(driver, username)
    task_list = wait_visible(driver, (By.ID, "task-list"))
    assert "Persistent task" in task_list.text


def test_19_health_endpoint_reports_ok(driver):
    driver.get(url("/health"))
    assert "ok" in driver.find_element(By.TAG_NAME, "body").text.lower()


def test_20_login_page_links_to_register(driver):
    driver.get(url("/login"))
    driver.find_element(By.ID, "register-link").click()
    wait_url_contains(driver, "/register")
    assert driver.find_element(By.TAG_NAME, "h1").text == "Create account"
