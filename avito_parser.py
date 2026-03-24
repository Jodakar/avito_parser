"""
Парсер Avito
Собирает данные с карточки товара: название, цена, описание
Сохраняет в Excel
"""

import time
import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
from fake_useragent import UserAgent

def setup_driver():
    """Настраивает и запускает браузер"""
    options = webdriver.ChromeOptions()
    
    # Маскируем автоматизацию
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    
    # Случайный User-Agent
    ua = UserAgent()
    options.add_argument(f"user-agent={ua.random}")
    
    # Опционально: без графического интерфейса (работает в фоне)
    # options.add_argument("--headless")
    
    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )
    
    # Убираем следы автоматизации
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    
    return driver

def parse_avito_item(url):
    """Парсит одну карточку товара на Avito"""
    
    print(f"🔄 Открываю страницу: {url}")
    driver = setup_driver()
    
    try:
        driver.get(url)
        
        # Ждём загрузки основного контента
        wait = WebDriverWait(driver, 10)
        wait.until(EC.presence_of_element_located((By.CLASS_NAME, "item-view")))
        
        # Небольшая пауза для полной загрузки
        time.sleep(3)
        
        # Получаем HTML
        html = driver.page_source
        soup = BeautifulSoup(html, "html.parser")
        
        # Пробуем найти название
        title = "Не найдено"
        title_selectors = [
            '[data-marker="item-view/title"]',
            'h1',
            '.title-info-title-text'
        ]
        for selector in title_selectors:
            title_elem = soup.select_one(selector)
            if title_elem:
                title = title_elem.text.strip()
                break
        
        # Пробуем найти цену
        price = "Не найдено"
        price_selectors = [
            '[itemprop="price"]',
            '[data-marker="item-view/item-price"]',
            '.price-value'
        ]
        for selector in price_selectors:
            price_elem = soup.select_one(selector)
            if price_elem:
                price = price_elem.text.strip()
                break
        
        # Пробуем найти описание
        description = "Не найдено"
        desc_selectors = [
            '[data-marker="item-view/item-description"]',
            '.item-description',
            '.description-text'
        ]
        for selector in desc_selectors:
            desc_elem = soup.select_one(selector)
            if desc_elem:
                description = desc_elem.text.strip()
                break
        
        print(f"📌 Название: {title}")
        print(f"💰 Цена: {price}")
        print(f"📝 Описание: {description[:150]}...")
        
        return {
            "Название": title,
            "Цена": price,
            "Описание": description,
            "Ссылка": url
        }
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return None
        
    finally:
        driver.quit()

def save_to_excel(data, filename="avito_items.xlsx"):
    """Сохраняет данные в Excel"""
    if not data:
        print("❌ Нет данных для сохранения")
        return
    
    df = pd.DataFrame([data])
    df.to_excel(filename, index=False)
    print(f"✅ Данные сохранены в {filename}")

def main():
    """Главная функция"""
    print("=" * 50)
    print("🚀 ПАРСЕР AVITO")
    print("=" * 50)
    
    # Ссылка на объявление
    url = "https://www.avito.ru/moskva/predlozheniya_uslug/prokat_exeed_lx_bez_voditelya_7957678143"
    
    # Парсим
    result = parse_avito_item(url)
    
    if result:
        # Сохраняем в Excel
        save_to_excel(result)
        
        print("\n📊 Результат:")
        print(f"   Название: {result['Название']}")
        print(f"   Цена: {result['Цена']}")
        print(f"   Описание: {result['Описание'][:100]}...")
    else:
        print("❌ Не удалось получить данные")

if __name__ == "__main__":
    main()