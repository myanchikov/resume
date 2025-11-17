from playwright.sync_api import Playwright, sync_playwright, expect
import time
from bs4 import BeautifulSoup
import apiclient
import httplib2
from oauth2client.service_account import ServiceAccountCredentials
# import pandas as pd
import requests
import gspread
from google.oauth2.service_account import Credentials
import openai
import os
from dotenv import load_dotenv

#  Парсинг всех акселераторов для стартапов с сайта get-investor.ru

load_dotenv()
openai.api_key = os.getenv('openai.api_key')
CREDENTIALS_FILE = os.getenv('CREDENTIALS_FILE')
SAMPLE_SPREADSHEET_ID_input = 'Ваш id гугл таблицы'
SAMPLE_RANGE_NAME = 'Accelerators!A1:AA1000'

def run(playwright: Playwright) -> None:
    browser = playwright.chromium.launch(headless=True, args=["--disable-popup-blocking"])
    # browser = playwright.chromium.launch(headless=False, args=["--disable-popup-blocking"])
    context = browser.new_context()
    page = context.new_page()
    page.goto("https://get-investor.ru/catalog/accelerators")

    time.sleep(20)
    soup = BeautifulSoup(page.content())
    data = []
    page.get_by_role("button", name="Закрыть диалоговое окно").click()
    k = 1
    count_pages = soup.find('div', class_='t-store__pagination').attrs.get('data-total-pages')
    while k <= int(count_pages):
        soup3 = BeautifulSoup(page.content())
        news = soup3.find('div',
                          class_='js-store-grid-cont t-store__grid-cont t-container t-store__grid-cont_mobile-grid t-store__mobile-two-columns')
        news = news.findAll('div', class_='js-product t-store__card t-col t-col_4 t-align_left t-item')

        for item in news:
            url = item.contents[0].contents[1].get("href")
            url2 = item.attrs.get('data-product-url')
            if len(item.contents[0].contents[3].contents[1].contents[1].contents) == 1:
                title = ""
                title2 = ""
            else:
                title = item.contents[0].contents[3].contents[1].contents[1].contents[1].contents[0].contents[0]
                title2 = item.contents[0].contents[3].contents[1].contents[1].contents[1].contents[1].contents[0]
            picture = item.attrs.get('data-product-img')
            tag = title2

            if "http" in url2:
                if title != "":
                    data.append([picture, url2, title, tag])
        if k < int(count_pages):
            page.locator("[data-page-num=\"" + str(k + 1) + "\"]").click()
            time.sleep(10)
        k = k + 1
    data_after = []
    print(data)
    z = 0
    for link in data:
        page.goto(link[1])
        soup2 = BeautifulSoup(page.content())
        news2 = soup2.find('div', class_='js-store-prod-text t-store__prod-popup__text t-descr t-descr_xxs')
        title_1 = ""
        title_2 = ""
        fond = ""
        region = ""
        cost = ""
        format = ""
        fields = ""
        i = 0
        t = 0
        print("title_1")
        if news2.contents[0] is not None and len(news2.contents[0]) != 1:
            while i < len(news2.contents[0].contents) - 2:
                if news2.contents[0].contents[i].find("http") != -1:
                    if "Учредитель" in news2.contents[0].contents[i].text:
                        fond = news2.contents[0].contents[i + 1].replace(": ", "", 1)
                        t = 1
                    elif "Регион" in news2.contents[0].contents[i].text:
                        # region = news2.contents[0].contents[i+1]
                        if news2.contents[0].contents[i + 1].text == "":
                            region = region + news2.contents[0].contents[i + 2].text + "\n"
                            t = 2
                        else:
                            region = region + news2.contents[0].contents[i + 1].text + "\n"
                            t = 1
                    elif "Стоимость" in news2.contents[0].contents[i].text:
                        # cost = news2.contents[0].contents[i+1]
                        if news2.contents[0].contents[i + 1].text == "":
                            cost = cost + news2.contents[0].contents[i + 2].text + "\n"
                            t = 2
                        else:
                            cost = cost + news2.contents[0].contents[i + 1].text + "\n"
                            t = 1
                    elif "Формат" in news2.contents[0].contents[i].text:
                        # format = news2.contents[0].contents[i+1]
                        if news2.contents[0].contents[i + 1].text == "":
                            format = format + news2.contents[0].contents[i + 2].text + "\n"
                            t = 2
                        else:
                            format = format + news2.contents[0].contents[i + 1].text + "\n"
                            t = 1
                    elif "Сайт" in news2.contents[0].contents[i].text:
                        if news2.contents[0].contents[i + 1].attrs.get("href") is not None:
                            url_1 = news2.contents[0].contents[i + 1].attrs.get("href")
                        else:
                            url_1 = news2.contents[0].contents[i + 1].contents[0].attrs.get("href")
                        t = 1
                    elif "Основные отрасли" in news2.contents[0].contents[i].text:
                        if news2.contents[0].contents[i + 1].text == "":
                            fields = fields + news2.contents[0].contents[i + 2].text + "\n"
                            t = 2
                        else:
                            fields = fields + news2.contents[0].contents[i + 1].text + "\n"
                            t = 1
                        # fields = news2.contents[0].contents[i+1]

                    elif len(news2.contents[0].contents[i].contents) < 2:
                        title_1 = title_1 + news2.contents[0].contents[i].text + "\n"
                    else:
                        r = 0
                        while r < len(news2.contents[0].contents[i].contents):
                            title_1 = title_1 + news2.contents[0].contents[i].contents[r].text + "\n"
                            r = r + 1
                else:
                    title_1 = title_1 + news2.contents[0].contents[i].text + "\n"

                i = i + 1 + t
                t = 0
        # url_1 = news2.contents[0].contents[len(news2.contents[0].contents)-2].attrs.get("href")
        j = 0
        print(link[1])
        print(link[2])
        print(title_1)
        # title_1_1 = news2.find('div', class_='js-store-prod-all-text').text
        # print("Полный текст")
        # print(title_1_1)

        print("title_2")
        while j < len(news2.contents[1].contents):
            # if news2.contents[1].contents[j].find("http") != -1:
            title_2 = title_2 + news2.contents[1].contents[j].text + "\n"
            # print(news2.contents[1].contents[j])
            j = j + 1
        # tag_1 = news2.contents[1].contents[0].text.replace("Организация: ", "")
        description = title_1 + title_2.strip()

        print(title_1.replace('\n\n', '\n') + title_2.strip())
        print(url_1)
        print("data_after")
        data_after.append([link[0], url_1, link[2], link[3], fond, region, cost, format, fields, description])
        print(data_after[z])
        print(z)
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
    sheet_id = 1886858707  # Please set the sheet ID.

    sheet = service.spreadsheets()
    result_input = sheet.values().get(spreadsheetId=SAMPLE_SPREADSHEET_ID_input,
                                      range=SAMPLE_RANGE_NAME).execute()
    values_input = result_input.get('values', [])
    x = len(data_after)
    i = 0
    while i < x:
        for j in range(1, len(values_input)):
            if data_after[i][2] == values_input[j][2] and data_after[i][1] == values_input[j][1]:
                del data_after[i]
                i = i - 1
                x = x - 1
                break
        i = i + 1
    for i in range(len(data_after)):
        time.sleep(1)
        sht = "Accelerators!A" + str(i + len(values_input) + 1) + ":J" + str(i + len(values_input) + 1)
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

    # Аутентификация в gspread
    gc = gspread.authorize(credentials)

    # Открываем Google Таблицу по идентификатору
    spreadsheet_id = SAMPLE_SPREADSHEET_ID_input
    worksheet = gc.open_by_key(spreadsheet_id).worksheet('Accelerators')

    # Получаем значения из указанного диапазона (столбец J)
    values_column_j = worksheet.get('J1:J1000')  # Измените диапазон, чтобы включить нужные строки
    links = worksheet.get('B1:B1000')
    # "Разворачиваем" список списков в один список
    values_column_data = [item[0] for item in values_column_j][1:]
    links_data = [item[0] for item in links][1:]

    for i in range(len(values_input) + 1, len(values_input) + len(data_after) + 1):
        time.sleep(5)  # чтобы преодолеть ограничение запросов в минуту. Тут текст короче, чем в акселях, поэтому обрабатываются значительно быстрее
        worksheet.update_cell(i, 11, gpt_summary_acs(values_column_data[i - 2], links_data[i - 2]))
    for i in range(len(values_input) + 1, len(values_input) + len(data_after) + 1):
        time.sleep(5)
        worksheet.update_cell(i, 12, gpt_summary_short_acs(values_column_data[i - 2]))
    # service = build('sheets', 'v4', credentials=creds)
    # requests = {
    #     "requests": [
    #         {
    #             "sortRange": {
    #                 "range": {
    #                     "sheetId": sheet_id,
    #                     "startRowIndex": 1,
    #                     # "startColumnIndex": 3
    #                 },
    #                 "sortSpecs": [
    #                     {
    #                         "dimensionIndex": 3,
    #                         "sortOrder": "ASCENDING"
    #                     }
    #                 ]
    #             }
    #         }
    #     ]
    # }
    # res = service.spreadsheets().batchUpdate(body=requests, spreadsheetId=spreadsheet_id).execute()
    # print(res)
    # ---------------------
    # context.close()
    # browser.close()


def gpt_summary_acs(text, link):
    completion = openai.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[
            {
                "role": "assistant",
                "content": f"Пожалуйста, предоставьте ключевую краткую информацию об акселераторе (максимум 15 строк), данные о котором я тебе дам, включая описание программы, длительность, финансовую поддержку (если предоставляется), особенности менторства и другие важные детали, которые могут быть полезными для стартапов. " +
                           f"Цель - сделать информацию привлекательной и мотивирующей для потенциальных участников. Обязательно выдели заголовок, информацию раздели на абзацы, а в конце напиши фразу, мотивирующую участие в акселераторе, используй небольшое количество эмодзи для лучшего представления текста. Помни, что ты не автор, а агрегатор информации про акселераторы. Поэтому всё пиши от третьего лица. Вот информация про акселератор: {text} В конце обязательно укажи ссылку {link}",
            },
        ],
    )
    print(completion.choices[0].message.content)
    return completion.choices[0].message.content


def gpt_summary_short_acs(text):
    completion = openai.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[
            {
                "role": "assistant",
                "content": f"Пожалуйста, предоставьте ключевую краткую информацию об акселераторе (максимум 2 строк), данные о котором я тебе дам, включая описание программы, длительность, финансовую поддержку (если предоставляется), особенности менторства и другие важные детали, которые могут быть полезными для стартапов. " +
                           f"Цель - сделать информацию привлекательной и мотивирующей для потенциальных участников. Обязательно выдели заголовок, информацию раздели на абзацы, а в конце напиши фразу, мотивирующую участие в акселераторе, используй небольшое количество эмодзи для лучшего представления текста. Помни, что ты не автор, а агрегатор информации про акселераторы. Поэтому всё пиши от третьего лица. Вот информация про акселератор: {text} В конце никогда не указывай ссылку!",
            },
        ],
    )
    print(completion.choices[0].message.content)
    return completion.choices[0].message.content


# def gpt_summary_acs(text, link):
#     model = "gpt-3.5-turbo"  # Подключаем ChatGPT
#     messages = []
#     # -*- coding: utf-8 -*-
#
#     message = (
#         "Пожалуйста, предоставьте ключевую краткую информацию об акселераторе (максимум 15 строк), данные о котором я тебе дам, включая описание программы, длительность, финансовую поддержку (если предоставляется), особенности менторства и другие важные детали, которые могут быть полезными для стартапов. "
#         "Цель - сделать информацию привлекательной и мотивирующей для потенциальных участников. Обязательно выдели заголовок, информацию раздели на абзацы, а в конце напиши фразу, мотивирующую участие в акселераторе, используй небольшое количество эмодзи для лучшего представления текста. Помни, что ты не автор, а агрегатор информации про акселераторы. Поэтому всё пиши от третьего лица. Вот информация про акселератор:" + text + "В конце укажи ссылку" + link
#     )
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
