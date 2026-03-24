"""
Парсер Avito
Режимы:
1 - Парсинг из файла links.txt
2 - Парсинг одной ссылки
3 - Поиск по запросу (сбор ссылок из поиска)
"""

import time
import os
import tempfile
import random
import pandas as pd
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup

LINKS_FILE = "links.txt"
DOWNLOADS_FOLDER = os.path.join(os.path.expanduser("~"), "Downloads")

def setup_driver(headless=False):
    options = Options()
    temp_user_data_dir = os.path.join(tempfile.gettempdir(), f"chrome_profile_{int(time.time())}_{random.randint(1000,9999)}")
    options.add_argument(f"--user-data-dir={temp_user_data_dir}")
    
    if headless:
        options.add_argument("--headless")
        options.add_argument("--window-size=1920,1080")
        options.add_argument("--disable-gpu")
    
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument("--lang=ru-RU")
    options.add_argument("--accept-language=ru-RU,ru;q=0.9")
    options.add_argument("--disable-notifications")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-logging")
    options.add_argument("--log-level=3")
    
    prefs = {
        "download.default_directory": DOWNLOADS_FOLDER,
        "download.prompt_for_download": False,
    }
    options.add_experimental_option("prefs", prefs)
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    return driver, temp_user_data_dir

def parse_single_item(url, headless=False):
    print(f"🔄 Парсинг: {url[:80]}...")
    driver, temp_dir = setup_driver(headless=headless)
    
    try:
        driver.get(url)
        time.sleep(3)
        html = driver.page_source
        soup = BeautifulSoup(html, "html.parser")
        
        title = "Не найдено"
        title_elem = soup.find("span", {"data-marker": "item-view/title"})
        if title_elem:
            title = title_elem.text.strip()
        if title == "Не найдено":
            h1 = soup.find("h1")
            if h1:
                title = h1.text.strip()
        
        price = "Не найдено"
        price_elem = soup.find("span", {"itemprop": "price"})
        if price_elem:
            price = price_elem.get("content", price_elem.text.strip())
        
        description = "Не найдено"
        desc_elem = soup.find("div", {"data-marker": "item-view/item-description"})
        if desc_elem:
            description = desc_elem.text.strip()[:500]
        
        print(f"   ✅ {title[:50]} - {price}")
        return {
            "Название": title,
            "Цена": price,
            "Описание": description,
            "Ссылка": url,
            "Дата": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
    except Exception as e:
        print(f"   ❌ Ошибка: {e}")
        return None
    finally:
        driver.quit()

def search_and_collect_links(query, pages=1, headless=False):
    """Ищет по запросу и собирает ссылки на товары"""
    print(f"🔍 Поиск: {query}")
    links = []
    driver, temp_dir = setup_driver(headless=headless)
    
    try:
        url = f"https://www.avito.ru/moskva?q={query.replace(' ', '+')}"
        driver.get(url)
        time.sleep(3)
        
        for page in range(1, pages + 1):
            print(f"   📄 Страница {page}")
            
            html = driver.page_source
            soup = BeautifulSoup(html, "html.parser")
            
            # Ищем все ссылки на товары
            items = soup.find_all("a", {"data-marker": "item-title"})
            for item in items:
                href = item.get("href")
                if href:
                    full_url = f"https://www.avito.ru{href}" if href.startswith("/") else href
                    links.append(full_url)
            
            # Переход на следующую страницу
            if page < pages:
                next_btn = driver.find_elements(By.CSS_SELECTOR, '[data-marker="pagination-button/next"]')
                if next_btn:
                    next_btn[0].click()
                    time.sleep(3)
                else:
                    break
        
        print(f"   ✅ Найдено ссылок: {len(links)}")
        return links
    except Exception as e:
        print(f"   ❌ Ошибка: {e}")
        return []
    finally:
        driver.quit()

def save_to_excel(data, filename):
    df = pd.DataFrame(data)
    filepath = os.path.join(DOWNLOADS_FOLDER, filename)
    df.to_excel(filepath, index=False)
    print(f"✅ Сохранено: {filepath}")
    return filepath

def main():
    print("=" * 60)
    print("🚀 ПАРСЕР AVITO")
    print("=" * 60)
    print("\nРежимы:")
    print("1 - Парсинг из файла links.txt")
    print("2 - Парсинг одной ссылки")
    print("3 - Поиск по запросу (сбор ссылок в файл)")
    
    mode = input("\n👉 Ваш выбор: ").strip()
    
    if mode == "1":
        if not os.path.exists(LINKS_FILE):
            print(f"❌ Файл {LINKS_FILE} не найден")
            return
        with open(LINKS_FILE, 'r') as f:
            links = [l.strip() for l in f if l.strip()]
        
        all_data = []
        for i, url in enumerate(links, 1):
            print(f"\n[{i}/{len(links)}]")
            result = parse_single_item(url)
            if result:
                all_data.append(result)
            time.sleep(random.uniform(3, 6))
        
        if all_data:
            save_to_excel(all_data, f"avito_links_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx")
    
    elif mode == "2":
        url = input("🔗 Введите ссылку: ").strip()
        result = parse_single_item(url)
        if result:
            save_to_excel([result], f"avito_item_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx")
    
    elif mode == "3":
        query = input("🔍 Введите поисковый запрос: ").strip()
        pages = int(input("📄 Количество страниц (1-5): ").strip() or "1")
        
        links = search_and_collect_links(query, pages)
        if links:
            # Сохраняем ссылки в файл
            with open(LINKS_FILE, 'w', encoding='utf-8') as f:
                for link in links:
                    f.write(link + "\n")
            print(f"\n✅ {len(links)} ссылок сохранено в {LINKS_FILE}")
            print("💡 Теперь можно запустить режим 1 для парсинга этих ссылок")
    
    else:
        print("❌ Неверный выбор")

if __name__ == "__main__":
    main()