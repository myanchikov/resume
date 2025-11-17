import re
from playwright.sync_api import Playwright, sync_playwright, expect
import time
from bs4 import BeautifulSoup as BS
import apiclient
# import googleapiclient.discovery as discovery
# from apiclient.discovery import build
import httplib2
from oauth2client.service_account import ServiceAccountCredentials

import requests
import feedparser
import datetime
import gspread
from google.oauth2.service_account import Credentials
import openai
import time
from google_acs import natasha_flag
from google_acs import the_same_news_articles
import os
from dotenv import load_dotenv

#  Парсинг всех новостей с сайта vc.ru/rss
load_dotenv()
openai.api_key = os.getenv('openai.api_key')
CREDENTIALS_FILE = os.getenv('CREDENTIALS_FILE')
SAMPLE_SPREADSHEET_ID_input = 'Ваш id гугл таблицы'
SAMPLE_RANGE_NAME = 'News_parser!A1:AA1000'

def run(playwright: Playwright) -> None:
    # browser = playwright.chromium.launch(headless=False, args=["--disable-popup-blocking"])
    browser = playwright.chromium.launch(headless=True, args=["--disable-popup-blocking"])
    context = browser.new_context()
    data = []
    data_after = []
    feed = feedparser.parse("https://vc.ru/rss")
    print(len(feed.entries))
    print(feed.entries[0].keys())
    for entry in feed.entries:
        print(entry)
        print(entry.title)
        print(entry.link)
        print(entry.summary)
        print(entry.published)
        description = entry.summary
        description = description[:description.find('<img')].strip()
        inctime = '%a, %d %b %Y %H:%M:%S'
        date1 = entry.published[:-6]
        date2 = datetime.datetime.strptime(date1, inctime)
        date = str(date2)
        # print(date)

        if len(entry.links) >= 2:
            picture = entry.links[1].href
            if picture.find('-/format/mp4/'):
                picture = "https://drive.google.com/file/d/13q_WQG8aGHX1Xl3cmGWR-uFgitxivtL2/view?usp=drive_link"
        else:
            picture = "https://drive.google.com/file/d/13q_WQG8aGHX1Xl3cmGWR-uFgitxivtL2/view?usp=drive_link"
        data.append([picture, entry.link, entry.title, date, description])

    for link in data:

        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_11_5) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/50.0.2661.102 Safari/537.36'}
        r = requests.get(link[1], headers=headers)
        soup = BS(r.text, "html.parser")
        if soup.find('div', class_='content__body') is not None:
            full_description = soup.find('div', class_='content__body').text
        else:
            continue
        # full_description = full_description.replace('\n\n\n', '\n\n')
        print(full_description.replace('\n', '.').replace('\r', '').replace('  ', ' '))

        data_after.append([link[0], link[1], link[2], link[3], link[4], full_description.strip()])



    # Читаем ключи из файла
    credentials = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE,
                                                                   ["https://www.googleapis.com/auth/spreadsheets",
                                                                    "https://www.googleapis.com/auth/drive"])

    httpAuth = credentials.authorize(httplib2.Http())  # Авторизуемся в системе
    service = apiclient.discovery.build('sheets', 'v4', http=httpAuth)  # Выбираем работу с таблицами и 4 версию API

    spreadsheet_id = SAMPLE_SPREADSHEET_ID_input  # Please set the spreadsheet ID.
    sheet_id = 1899490963  # Please set the sheet ID.

    # driveService = apiclient.discovery.build('drive', 'v3',
    #                                          http=httpAuth)  # Выбираем работу с Google Drive и 3 версию API
    # access = driveService.permissions().create(
    #     fileId=SAMPLE_SPREADSHEET_ID_input,
    #     body={'type': 'user', 'role': 'writer', 'emailAddress': 'de3bot@gmail.com'},
    #     # Открываем доступ на редактирование
    #     fields='id'
    # ).execute()

    sheet = service.spreadsheets()
    result_input = sheet.values().get(spreadsheetId=SAMPLE_SPREADSHEET_ID_input,
                                      range=SAMPLE_RANGE_NAME).execute()
    values_input = result_input.get('values', [])
    x = len(data_after)
    i = 0
    while i < x:
        for j in range(1, len(values_input)):
            if data_after[i][2] == values_input[j][2]:
                del data_after[i]
                i = i - 1
                x = x - 1
                break
        i = i + 1

    # код удаляет новости начинающиеся "День x"
    x = len(data_after)
    i = 0

    while i < x:
        if data_after[i][2].split()[0] == "День" and re.fullmatch("\d+", data_after[i][2].split()[1][:-1]):
            del data_after[i]
            i = i - 1
            x = x - 1
        i = i + 1

    x = len(data_after)
    i = 0

    while i < x:
        if not natasha_flag.get_post_flag(data_after[i][5]):
            del data_after[i]
            i = i - 1
            x = x - 1
        i = i + 1

    x = len(data_after)
    i = 0
    while i < x:
        y = data_after[i][2]
        for j in range(1, len(values_input)):
            if the_same_news_articles.get_flag(y.replace('-', ' '), values_input[j][2].replace('-', ' ')):
                del data_after[i]
                i = i - 1
                x = x - 1
                break
        i = i + 1

    for i in range(len(data_after)):
        sht = "News_parser!A" + str(i + len(values_input) + 1) + ":F" + str(i + len(values_input) + 1)
        results = service.spreadsheets().values().batchUpdate(spreadsheetId=SAMPLE_SPREADSHEET_ID_input, body={
            "valueInputOption": "USER_ENTERED",
            # Данные воспринимаются, как вводимые пользователем (считается значение формул)
            "data": [
                {"range": sht,
                 "majorDimension": "ROWS",  # Сначала заполнять строки, затем столбцы
                 "values": [data_after[i]]}
            ]
        }).execute()
    print('https://docs.google.com/spreadsheets/d/' + SAMPLE_SPREADSHEET_ID_input)

    # код chatGPT от Ани
    # Аутентификация в gspread
    gc = gspread.authorize(credentials)

    # Открываем Google Таблицу по идентификатору
    spreadsheet_id = SAMPLE_SPREADSHEET_ID_input
    worksheet = gc.open_by_key(spreadsheet_id).worksheet('News_parser')

    # Получаем значения из указанного диапазона (столбец J)
    values_column_j = worksheet.get('F1:F1000')  # Измените диапазон, чтобы включить нужные строки
    links = worksheet.get('B1:B1000')
    # "Разворачиваем" список списков в один список
    values_column_data = [item[0] for item in values_column_j][1:]
    links_data = [item[0] for item in links][1:]

    for i in range(len(values_input) + 1, len(values_input) + len(data_after) + 1):
        time.sleep(5)
        worksheet.update_cell(i, 7, gpt_summary_acs(values_column_data[i - 2], links_data[i - 2]))

    # service = build('sheets', 'v4', credentials=creds)
    request = {
        "requests": [
            {
                "sortRange": {
                    "range": {
                        "sheetId": sheet_id,
                        "startRowIndex": 1,
                        # "startColumnIndex": 3
                    },
                    "sortSpecs": [
                        {
                            "dimensionIndex": 3,
                            "sortOrder": "DESCENDING"
                        }
                    ]
                }
            }
        ]
    }
    res = service.spreadsheets().batchUpdate(body=request, spreadsheetId=spreadsheet_id).execute()
    # print(res)
    if len(values_input) > 70:
        request = {
            "requests": [
                {
                    "deleteDimension": {
                        "range": {
                            "sheetId": sheet_id,
                            "dimension": "ROWS",
                            "startIndex": 50,
                            "endIndex": len(values_input)
                        }
                    }
                }
            ]
        }
        res = service.spreadsheets().batchUpdate(body=request, spreadsheetId=spreadsheet_id).execute()
    # ---------------------
    context.close()
    browser.close()


def gpt_summary_acs(text, link):
    completion = openai.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[
            {
                "role": "assistant",
                "content": f"Представь, что ты копирайтер новостей для платформы предпринимателей. Напиши краткий пересказ новости (не более 10 строк), "
                           f"основные моменты. Информацию представь структурированным образом на русском языке, используй для оформления"
                           f"небольшое количество эмодзи в начале абзаца или в конце(не более 5 разных)" +
                           f"Пересказ не должен содержать призывов подписаться на что-либо и хештегов" +
                           f"В последней строчке обязательно напиши фразу Новостной ресурс: {link}" +
                           f"Я дам тебе чаевые, если ты всё сделаешь правильно и обязательно оставишь сссылку на новость в конце" +
                           f"В самое последней строке обязательно напиши. Подписывайтесь на наш телеграм-канал DE3, чтобы оставаться в курсе последних новостей и событий:" +
                           f"https://t.me/De3ru" +
                           f"Вот текст новости: {text}",
            },
        ],
    )
    print(completion.choices[0].message.content[:3500])
    return completion.choices[0].message.content[:3500]


# def gpt_summary_acs(text, link):
#     model = "gpt-3.5-turbo"  # Подключаем ChatGPT
#     messages = []
#     message = (
#         "Представь, что ты копирайтер новостей для платформы предпринимателей. Напиши краткий пересказ новости (не более 10 строк), "
#         "основные моменты. Информацию представь структурированным образом на русском языке, используй для оформления"
#         "небольшое количество эмодзи в начале абзаца или в конце(не более 5 разных)" +
#         "Пересказ не должен содержать призывов подписаться на что-либо и хештегов" +
#         "В последней строчке обязательно напиши фразу Новостной ресурс:" + link +
#         "Я дам тебе чаевые, если ты всё сделаешь правильно и обязательно оставишь сссылку на новость в конце" +
#         "В самое последней строке обязательно напиши. Подписывайтесь на наш телеграм-канал DE3, чтобы оставаться в курсе последних новостей и событий:" + 'https://t.me/De3ru'
#                                                                                                                                                           "Вот текст новости: " + text
#     )
#
#     messages.append(
#         {"role": "assistant", "content": message[:3500]  # Укорачиваем, чтобы ChatGPT не ругался
#          }
#     )
#
#     completion = openai.ChatCompletion.create(model=model,
#                                               messages=messages,
#                                               )
#     # completion.choices представляет собой список возможных вариантов ответов, сгенерированных моделью чат-бота. Каждый вариант ответа содержит свойство message, которое представляет собой объект сообщения с двумя свойствами: role (роль отправителя) и content (содержание сообщения).
#     # Мы берем первый (нулевой) элемент-первый вариант ответа, сгенерированный моделью.
#     decoded_response = completion.choices[0].message.content.encode('utf-8').decode('utf-8')
#     return decoded_response


with sync_playwright() as playwright:
    run(playwright)
