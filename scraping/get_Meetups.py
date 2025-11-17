from playwright.sync_api import Playwright, sync_playwright, expect, TimeoutError
import time
from bs4 import BeautifulSoup
import apiclient
# import googleapiclient.discovery as discovery
# from apiclient.discovery import build
import httplib2
from oauth2client.service_account import ServiceAccountCredentials
# import pandas as pd
import requests
import gspread
from google.oauth2.service_account import Credentials
import openai
import time

import os
from dotenv import load_dotenv

#  Парсинг всех мероприятий для стартапов с сайта get-investor.ru
load_dotenv()
openai.api_key = os.getenv('openai.api_key')
CREDENTIALS_FILE = os.getenv('CREDENTIALS_FILE')
SAMPLE_SPREADSHEET_ID_input = 'Ваш id гугл таблицы'
SAMPLE_RANGE_NAME = 'Meetups!A1:AA1000'

def run(playwright: Playwright) -> None:
    #browser = playwright.chromium.launch(headless=False, args=["--disable-popup-blocking"])
    browser = playwright.chromium.launch(headless=True, args=["--disable-popup-blocking"])
    context = browser.new_context()
    page = context.new_page()
    try:
        page.goto("https://get-investor.ru/events-calendar")
    except:  # noqa: E722
        print("Not today")

    time.sleep(20)
    soup = BeautifulSoup(page.content())
    data = []
    page.get_by_role("button", name="Закрыть диалоговое окно").click()

    news = soup.find('div', class_='js-store-grid-cont t-store__grid-cont t-container t-store__grid-cont_mobile-grid')
    news = news.findAll('div', class_='js-product t-store__card t-col t-col_4 t-align_left t-item')
    for item in news:

        url = item.contents[0].contents[1].get("href")
        url2 = item.attrs.get('data-product-url')
        title = item.contents[0].contents[3].contents[1].contents[1].contents[1].contents[0].contents[0]
        title2 = item.contents[0].contents[3].contents[1].contents[1].contents[1].contents[1].contents[0]
        picture = item.attrs.get('data-product-img')
        tag = title2

        ch = ' - '
        ch2 = "Прием заявок до "
        ch3 = "."

        if ch in tag:
            empty_list = tag.split(ch)
            if len(empty_list[0]) == 1:
                xtag = "0" + empty_list[0] + empty_list[1][2:]
                xstart = change_month(xtag).replace(" ", "")
                xfinish = change_month(empty_list[1]).replace(" ", "")
            elif len(empty_list[0]) < 5:
                xtag = empty_list[0] + empty_list[1][2:]
                xstart = change_month(xtag).replace(" ", "")
                xfinish = change_month(empty_list[1]).replace(" ", "")
            else:
                xtag = empty_list[0] + empty_list[1][-7:]
                xstart = change_month(xtag).replace(" ", "")
                xfinish = change_month(empty_list[1]).replace(" ", "")
        else:
            if ch2 in tag:
                xstart = "01.01.2024"
                xfinish = change_month(tag).replace("Прием заявок до ", "").replace(" ", "")
            else:
                xstart = change_month(tag).replace(" ", "")
                xfinish = change_month(tag).replace(" ", "")

        if ch3 in xstart:
            empty_list = xstart.split(ch3)
            if len(empty_list[0]) < 2:
                xstart = "0" + xstart
        if ch3 in xfinish:
            empty_list = xfinish.split(ch3)
            if len(empty_list[0]) < 2:
                xfinish = "0" + xfinish

        print("Дата: " + tag)
        print("Старт: " + xstart)
        print("Конец: " + xfinish)
        data.append([picture, url2, title, xstart, xfinish])

    data_after = []
    z = 0
    for link in data:
        #time.sleep(10)
        page.goto(link[1])
        soup2 = BeautifulSoup(page.content())
        news2 = soup2.find('div', class_='js-store-prod-text t-store__prod-popup__text t-descr t-descr_xxs')
        title_1 = ""
        title_2 = ""

        i = 0
        print("title_1")
        if len(news2.contents[0]) != 1:
            while i < len(news2.contents[0].contents) - 1:
                # if news2.contents[0].contents[i].find("http") != -1:
                title_1 = title_1 + news2.contents[0].contents[i].text + "\n"
                #     #print(news2.contents[0].contents[i]+"\n")
                # else:
                #     if news2.contents[0].contents[i].attrs.get("href") is not None:
                #         title_1 = title_1 + news2.contents[0].contents[i].text
                #         url_0 = news2.contents[0].contents[i].attrs.get("href")
                #         title_1 = title_1 + url_0
                i = i + 1
            if news2.contents[0].contents[len(news2.contents[0].contents)-1].find("http") != -1:
                url_1 = news2.contents[0].contents[len(news2.contents[0].contents)-1].attrs.get("href")
                if url_1 is None:
                    url_1 = "Ссылка не найдена"
            else:
                url_1 = "Ссылка не найдена"
            j = 0

            while j < len(news2.contents[1].contents):
                #if news2.contents[1].contents[j].find("http") != -1:
                title_2 = title_2 + news2.contents[1].contents[j].text +"\n"
                    #print(news2.contents[1].contents[j])
                j = j + 1
            tag_1 = news2.contents[1].contents[0].text.replace("Тип мероприятия: ", "")
            fond = ""
            description = title_1.replace('\n\n', '\n') + title_2.strip()
            print(tag_1)
            print(title_1.replace('\n\n', '\n') + title_2.strip())
            print(url_1)

            data_after.append([link[0], url_1, link[2], link[3], link[4], tag_1, fond, description])
            z = z + 1
    context.close()
    browser.close()


    # Читаем ключи из файла
    credentials = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE,
                                                                   ["https://www.googleapis.com/auth/spreadsheets",
                                                                    "https://www.googleapis.com/auth/drive"])

    httpAuth = credentials.authorize(httplib2.Http())  # Авторизуемся в системе
    service = apiclient.discovery.build('sheets', 'v4', http=httpAuth)  # Выбираем работу с таблицами и 4 версию API

    spreadsheet_id = SAMPLE_SPREADSHEET_ID_input  # Please set the spreadsheet ID.
    sheet_id = 1349255136  # Please set the sheet ID.

    sheet = service.spreadsheets()
    result_input = sheet.values().get(spreadsheetId=SAMPLE_SPREADSHEET_ID_input,
                                      range=SAMPLE_RANGE_NAME).execute()
    values_input = result_input.get('values', [])
    x = len(data_after)
    i = 0
    while i < x:
        for j in range(1, len(values_input)):
            if data_after[i][2] == values_input[j][2] and data_after[i][4] == values_input[j][4]:
                del data_after[i]
                i = i - 1
                x = x - 1
                break
        i = i + 1
    for i in range(len(data_after)):
        sht = "Meetups!A" + str(i + len(values_input) + 1) + ":H" + str(i + len(values_input) + 1)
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
    gc = gspread.authorize(credentials)
    spreadsheet_id = SAMPLE_SPREADSHEET_ID_input
    worksheet = gc.open_by_key(spreadsheet_id).worksheet('Meetups')

    # Получаем значения из указанного диапазона (столбец J)
    values_column_j = worksheet.get('H1:H1000')  # Измените диапазон, чтобы включить нужные строки
    links = worksheet.get('B1:B1000')
    # "Разворачиваем" список списков в один список
    values_column_data = [item[0] for item in values_column_j][1:]
    links_data = [item[0] for item in links][1:]

    for i in range(len(values_input) + 1, len(values_input) + len(data_after) + 1):
        time.sleep(5)  # чтобы преодолеть ограничение запросов в минуту. Тут текст короче, чем в акселях, поэтому обрабатываются значительно быстрее
        worksheet.update_cell(i, 9, gpt_summary_acs(values_column_data[i - 2], links_data[i - 2]))

    # service = build('sheets', 'v4', credentials=creds)
    requests = {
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
                            "dimensionIndex": 4,
                            "sortOrder": "ASCENDING"
                        }
                    ]
                }
            }
        ]
    }
    res = service.spreadsheets().batchUpdate(body=requests, spreadsheetId=spreadsheet_id).execute()
    print(res)
    # ---------------------
    #context.close()
    #browser.close()

def gpt_summary_acs(text, link):
    completion = openai.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[
            {
                "role": "assistant",
                "content": f"Пожалуйста, предоставь ключевую краткую информацию о митапе(максимум 10 строк), информацию о котором я тебе дам. Обязательно выдели заголовок, информацию раздели на абзацы и используй уместные эмодзи, а в конце напиши фразу, мотивирующую на посещение этого собятия. Помни, что ты не автор, а агрегатор информации про митапы, поэтому всё пиши от третьего лица.Вот информация про митап: {text} В конце обязательно укажи ссылку {link}",
            },
        ],
    )
    print(completion.choices[0].message.content)
    return completion.choices[0].message.content

# def gpt_summary_acs(text, link):
#     model = "gpt-3.5-turbo"  # Подключаем ChatGPT
#     messages = []
#     message = "Пожалуйста, предоставь ключевую краткую информацию о митапе(максимум 10 строк), информацию о котором я тебе дам. Обязательно выдели заголовок, информацию раздели на абзацы и используй уместные эмодзи, а в конце напиши фразу, мотивирующую на посещение этого собятия. Помни, что ты не автор, а агрегатор информации про митапы, поэтому всё пиши от третьего лица.Вот информация про митап:" + text + "В конце обязательно укажи ссылку" + link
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

def change_month(x):
    return x.replace(" января ", ".01.").replace(" февраля ", ".02.").replace(" марта ", ".03.").replace(" апреля ",
                                                                                                         ".04.").replace(
        " мая ", ".05.").replace(" июня ", ".06.").replace(" июля ", ".07.").replace(" августа ", ".08.").replace(
        " сентября ", ".09.").replace(" октября ", ".10.").replace(" ноября ", ".11.").replace(" декабря ", ".12.").replace("2023 г.", " 2024").replace("2024 г.", " 2024")


with sync_playwright() as playwright:
    run(playwright)

