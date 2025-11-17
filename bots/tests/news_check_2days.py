from playwright.sync_api import Playwright, sync_playwright, expect
import apiclient
import httplib2
from oauth2client.service_account import ServiceAccountCredentials

import requests
import datetime
import gspread
import openai
import os
from dotenv import load_dotenv

# Проверка, что новости на плфторме не обновлялись более 2 суток
load_dotenv()
openai.api_key = os.getenv('openai.api_key')
CREDENTIALS_FILE = os.getenv('CREDENTIALS_FILE')
SAMPLE_SPREADSHEET_ID_input = 'Ваш id гугл таблицы'
token = os.getenv('token') # <<< Ваш токен
ac = 'Ваш Telegram id '

def run(playwright: Playwright) -> None:
    #browser = playwright.chromium.launch(headless=False, args=["--disable-popup-blocking"])
    browser = playwright.chromium.launch(headless=True, args=["--disable-popup-blocking"])
    context = browser.new_context()
    credentials = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE,
                                                                   ["https://www.googleapis.com/auth/spreadsheets",
                                                                    "https://www.googleapis.com/auth/drive"])

    httpAuth = credentials.authorize(httplib2.Http())  # Авторизуемся в системе
    service = apiclient.discovery.build('sheets', 'v4', http=httpAuth)  # Выбираем работу с таблицами и 4 версию API

    spreadsheet_id = SAMPLE_SPREADSHEET_ID_input  # Please set the spreadsheet ID.
    sheet_id = 1899490963  # Please set the sheet ID.
    gc = gspread.authorize(credentials)

    # Открываем Google Таблицу по идентификатору
    spreadsheet_id = SAMPLE_SPREADSHEET_ID_input
    worksheet = gc.open_by_key(spreadsheet_id).worksheet('News_parser')

    # Получаем значения из указанного диапазона (столбец D)
    values_column_j = worksheet.get('D1:D100')  # Измените диапазон, чтобы включить нужные строки
    links = worksheet.get('B1:B100')
    # "Разворачиваем" список списков в один список
    values_column_data = [item[0] for item in values_column_j][1:]
    date1 = values_column_data[0]
    print(values_column_data[0])
    date1 = datetime.datetime.strptime(values_column_data[0], '%Y-%m-%d %H:%M:%S').date()

    date2 = datetime.datetime.today().date()
    print(date2)

    dif = date2 - date1
    print(dif)
    result = str(dif).split(",")
    if result[0] == "2 days":
        notification_text = "Новости не обновлялись больше суток!"
        url = f"https://api.telegram.org/bot{token}/sendMessage?chat_id={ac}&text={notification_text}"
        print(requests.get(url).json())
        print(notification_text)


    context.close()
    browser.close()

with sync_playwright() as playwright:
    run(playwright)

