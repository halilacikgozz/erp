"""Firefox acceptance test for the temporary Docker Compose test service."""
import os
from selenium.webdriver import Firefox, FirefoxOptions
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

URL = "http://127.0.0.1:18963"
options = FirefoxOptions()
options.add_argument("-headless")
options.set_preference("signon.rememberSignons", False)
driver = Firefox(options=options, service=Service(os.getenv("GECKODRIVER", "/snap/bin/firefox.geckodriver")))


def find(selector):
    return driver.find_element(By.CSS_SELECTOR, selector)


def visit(path):
    driver.get(f"{URL}/firma/1/{path}/")


def press(selector):
    elem = find(selector)
    driver.execute_script('arguments[0].scrollIntoView({block:"center"})', elem)
    elem.click()
    WebDriverWait(driver, 5).until(lambda d: d.execute_script("return document.readyState") == "complete")


def receive(ref, qty, accepted):
    find("input[name=reference]").send_keys(ref)
    find("input[name=lot_code]").send_keys("LOT" + ref)
    find("input[name=quantity]").send_keys(qty)
    press('form[action$="/teslim/"] button')
    find("input[name=accepted]").send_keys(accepted)
    if qty != accepted:
        find("input[name=reason]").send_keys("Test ret")
    press('form[action$="/kontrol/"] button')


try:
    driver.set_window_size(1350, 940)
    driver.get(URL)
    assert driver.current_url.startswith(URL + "/giris/")
    find("#id_username").send_keys("test_user")
    find("#id_password").send_keys(os.environ["TEMP_BROWSER_PASS"])
    find("button").click()
    WebDriverWait(driver, 10).until(lambda d: "/firma/1/" in d.current_url)
    press("tbody td a")
    press('form[action$="/gonder/"] button')
    find("input[name=quantity]").send_keys("20")
    press("button[value=reserve]")
    assert "E2E lotundan" in find("main").text
    driver.execute_script("document.querySelector('input[name=deadline]').value='2026-12-01'")
    press("button[value=purchase]")
    visit("satin-alma")
    assert "44" in find("tbody").text
    press("details summary")
    find("details input[name=supplier]").send_keys("Test Sac")
    press("details form button")
    press('a[href*="#talep-"]')
    receive("001", "44", "40")
    assert "Teslim bekleyen 4," in find("main").text
    receive("002", "4", "4")
    assert "Teslim alındı" in find("main").text
    visit("planlama")
    assert "Ayrılan 64" in find("main").text and "Eksik 0" in find("main").text
    find('input[name=responsible]').send_keys("Test sorumlu")
    press("button[value=issue]")
    assert "IE-" in find("h1").text and "Test sorumlu" in find("main").text
    visit("planlama")
    assert "Plan kilitli" in find("main").text
    visit("is-emirleri")
    press("tbody a")
    press("details summary")
    find("input[name=reason]").send_keys("Plan revizyonu")
    press("details button")
    assert "İptal edildi" in find("main").text
    visit("stok/rezervasyonlar")
    assert "3 rezervasyon" in find("main").text
    visit("planlama")
    find('input[name=responsible]').send_keys("Test sorumlu")
    press("button[value=issue]")
    driver.execute_script("document.querySelector('#id_starts').value='2026-12-01T08:00';"
                          "document.querySelector('#id_ends').value='2026-12-01T12:00'")
    press("#booking button")
    assert "Kapasite planı güncellendi" in find("main").text
    visit("is-emirleri/takvim")
    assert "Pres 7" in find("tbody").text
    press("tbody a")
    for period, quantity in [("Gündüz", "3"), ("Gece", "5")]:
        find("#shift-form input[name=period]").send_keys(period)
        find("#shift-form input[name=minutes]").send_keys("120")
        find("#shift-form input[name=quantity]").send_keys(quantity)
        press("#shift-form button")
        assert "Vardiya ve malzeme hareketleri kaydedildi" in find("main").text
        for kind in ("approve", "ship"):
            find(f".{kind} input[name=quantity]").send_keys(quantity)
            find(f".{kind} input[name=reference]").send_keys(period + kind)
            press(f".{kind} button")
            assert "İşlem kaydedildi" in find("main").text
    assert "Tamamlandı" in find("main").text
    visit("planlama")
    assert "Tüketilen 64" in find("main").text
    visit("is-emirleri/rapor")
    assert "2 bildirim" in find("main").text and "DEMO-SAC" in find("main").text
    print("PASS: 20 + 40 + 4 = 64, 3 + 5 = 8")
finally:
    driver.quit()
