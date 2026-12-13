import os
import uuid

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000").rstrip("/")
PASSWORD = "Passw0rd!"


def url(path):
    return BASE_URL + path


def unique_user():
    return "user_" + uuid.uuid4().hex[:8]


def wait_visible(driver, locator, timeout=10):
    return WebDriverWait(driver, timeout).until(EC.visibility_of_element_located(locator))


def wait_url_contains(driver, fragment, timeout=10):
    WebDriverWait(driver, timeout).until(EC.url_contains(fragment))


def register(driver, username, password=PASSWORD):
    driver.get(url("/register"))
    driver.find_element(By.ID, "username").send_keys(username)
    driver.find_element(By.ID, "password").send_keys(password)
    driver.find_element(By.ID, "register-btn").click()


def login(driver, username, password=PASSWORD):
    driver.get(url("/login"))
    driver.find_element(By.ID, "username").send_keys(username)
    driver.find_element(By.ID, "password").send_keys(password)
    driver.find_element(By.ID, "login-btn").click()


def logout(driver):
    driver.find_element(By.ID, "logout-link").click()
    wait_url_contains(driver, "/login")


def create_and_login(driver):
    username = unique_user()
    register(driver, username)
    wait_url_contains(driver, "/login")
    login(driver, username)
    wait_visible(driver, (By.ID, "welcome"))
    return username


def task_items(driver):
    return driver.find_elements(By.CSS_SELECTOR, "#task-list li")


def add_task(driver, title, course="", priority="medium"):
    before = len(task_items(driver))
    driver.find_element(By.ID, "task-title").send_keys(title)
    driver.find_element(By.ID, "task-course").send_keys(course)
    Select(driver.find_element(By.ID, "task-priority")).select_by_value(priority)
    driver.find_element(By.ID, "add-btn").click()
    WebDriverWait(driver, 10).until(lambda d: len(task_items(d)) > before)
