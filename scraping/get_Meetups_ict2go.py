# Подключаем библиотеки
# import apiclient.discovery
import string
import sys
import apiclient
# import googleapiclient.discovery as discovery
# from apiclient.discovery import build
import httplib2
from oauth2client.service_account import ServiceAccountCredentials
#import pandas as pd
import requests
from playwright.sync_api import Playwright, sync_playwright, expect
import gspread
import openai
import time

from bs4 import BeautifulSoup as BS
import os
from dotenv import load_dotenv

#  Парсинг всех событий для стартапов с сайта ict2go.ru
load_dotenv()
openai.api_key = os.getenv('openai.api_key')
CREDENTIALS_FILE = os.getenv('CREDENTIALS_FILE')
SAMPLE_SPREADSHEET_ID_input = 'Ваш id гугл таблицы'
SAMPLE_RANGE_NAME = 'Meetups!A1:AA1000'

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

data = []
url = "https://ict2go.ru/themes/startups/"
#r = requests.get(url)
headers = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_11_5) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/50.0.2661.102 Safari/537.36'}
r = requests.get(url, headers=headers)
#soup = BS(r.text, 'lxml')
soup = BS(r.text, "html.parser")


new_main = soup.find('div', class_='index-events special')
if new_main is not None:
    new_main = new_main.find('div', class_='index-events-item media')
if new_main:
    link = new_main.contents[1].get('href')
    if len(new_main.contents[1].contents) > 1:
        picture = "https://ict2go.ru" + new_main.contents[1].contents[1].attrs.get('src')
    else:
        picture = 'https://placepic.ru/wp-content/uploads/2021/07/8-28.jpg'
    date = new_main.contents[3].contents[3].contents[0]
    date = date[:-3]
    date_finish = date
    title = new_main.contents[3].contents[5].contents[0]
    fond = new_main.contents[3].contents[1].contents[1].contents[0]

    tag = new_main.contents[3].contents[3].contents[1].contents[0]

    description = ''
    data.append([picture, link, title, date, date_finish, tag, fond, description])



news = soup.find('div', class_='events-container')
news = news.findAll('div', class_='index-events-item media')

for new in news:
    #ox = new.find('div', class_='index-events-item media')
    link = "https://ict2go.ru" + new.contents[1].get('href')
    if len(new.contents[1].contents) > 1:
        picture = "https://ict2go.ru" + new.contents[1].contents[1].attrs.get('src')
    else:
        picture = 'https://placepic.ru/wp-content/uploads/2021/07/8-28.jpg'
    date = new.contents[3].contents[3].contents[0]
    date = date[:-3]
    date_finish = date
    title = new.contents[3].contents[5].contents[0].rstrip().strip()
    fond = new.contents[3].contents[1].contents[1].contents[0].rstrip().strip()

    tag = new.contents[3].contents[3].contents[1].contents[0]


    headers2 = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_11_5) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/50.0.2661.102 Safari/537.36'}
    r2 = requests.get(link, headers=headers2)
    soup2 = BS(r2.text, "html.parser")
    description = soup2.find('div', class_='main container').find('div', class_='tabs').find('div', class_='tab-item description-info')
    description = description.text.rstrip().strip()
    data.append([picture, link, title, date, date_finish, tag, fond, description])

print(data)
#header = ['picture', 'link', 'title', 'date', 'date_finish', 'tag', 'fond', 'description']

# Читаем ключи из файла
credentials = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE,
                                                               ["https://www.googleapis.com/auth/spreadsheets",
                                                                "https://www.googleapis.com/auth/drive"])

httpAuth = credentials.authorize(httplib2.Http())  # Авторизуемся в системе
service = apiclient.discovery.build('sheets', 'v4', http=httpAuth)  # Выбираем работу с таблицами и 4 версию API

spreadsheet_id = SAMPLE_SPREADSHEET_ID_input  # Please set the spreadsheet ID.
sheet_id = 1349255136  # Please set the sheet ID.

# results = service.spreadsheets().values().batchUpdate(spreadsheetId=SAMPLE_SPREADSHEET_ID_input, body={
#     "valueInputOption": "USER_ENTERED",
#     # Данные воспринимаются, как вводимые пользователем (считается значение формул)
#     "data": [
#         {"range": "Meetups!A1:H2000",
#          "majorDimension": "ROWS",  # Сначала заполнять строки, затем столбцы
#          "values": [header]}
#     ]
# }).execute()

sheet = service.spreadsheets()
result_input = sheet.values().get(spreadsheetId=SAMPLE_SPREADSHEET_ID_input,
                                  range=SAMPLE_RANGE_NAME).execute()
values_input = result_input.get('values', [])
x = len(data)
i = 0
while i < x:
    for j in range(1, len(values_input)):
        if data[i][2] == values_input[j][2] and data[i][4] == values_input[j][4] or len(data[i][7]) < 10:
            del data[i]
            i = i - 1
            x = x - 1
            break
    i = i + 1
for i in range(len(data)):
    sht = "Meetups!A" + str(i+len(values_input)+1) + ":H" + str(i+len(values_input)+1)
    results = service.spreadsheets().values().batchUpdate(spreadsheetId=SAMPLE_SPREADSHEET_ID_input, body={
        "valueInputOption": "USER_ENTERED",
        # Данные воспринимаются, как вводимые пользователем (считается значение формул)
        "data": [
            {"range": sht,
             "majorDimension": "ROWS",  # Сначала заполнять строки, затем столбцы
             "values": [data[i]]}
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

for i in range(len(values_input) + 1, len(values_input) + len(data) + 1):
    time.sleep(
        5)  # чтобы преодолеть ограничение запросов в минуту. Тут текст короче, чем в акселях, поэтому обрабатываются значительно быстрее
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
