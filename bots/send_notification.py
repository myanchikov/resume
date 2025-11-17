import os
import time
#import pprint
import telebot
from telebot import types
import datetime
import re
import requests
import apiclient
#import time
from datetime import datetime
import httplib2
from oauth2client.service_account import ServiceAccountCredentials

# Бот отправляет Telegram-уведомления пользователям о событии на платформе

token = 'Your Telegram token'  
SAMPLE_SPREADSHEET_ID_input = 'Your Google Sheets id'

SAMPLE_RANGE_NAME = 'A1:AA1000'
CREDENTIALS_FILE = 'Your Google.json'
bot = telebot.TeleBot(token)

users = {}
projects = {}
conversations = {}

EMAIL_REGEX = re.compile(r"[^@]+@[^@]+\.[^@]+")

def check_news():
    credentials = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE,
                                                                   ["https://www.googleapis.com/auth/spreadsheets",
                                                                    "https://www.googleapis.com/auth/drive"])
    httpAuth = credentials.authorize(httplib2.Http())  # Let's log in to the system
    service = apiclient.discovery.build('sheets', 'v4', http=httpAuth)  # 4 version API
    spreadsheetId = SAMPLE_SPREADSHEET_ID_input

    print('https://docs.google.com/spreadsheets/d/' + spreadsheetId)
    accounts = service.spreadsheets().values().get(spreadsheetId=spreadsheetId, range="Users_news!G1:G").execute()
    descriptions = service.spreadsheets().values().get(spreadsheetId=spreadsheetId, range="Users_news!E1:E").execute()
    date_events = service.spreadsheets().values().get(spreadsheetId=spreadsheetId, range="Users_news!D1:D").execute()
    push_reg = service.spreadsheets().values().get(spreadsheetId=spreadsheetId, range="Users_reg!F1:F").execute()
    accounts_reg = service.spreadsheets().values().get(spreadsheetId=spreadsheetId, range="Users_reg!A1:A").execute()

    accounts_reg_set = set()
    for i in range(len(accounts_reg['values'])):
        if push_reg['values'][i][0] == "FALSE":
            accounts_reg_set.add(accounts_reg['values'][i][0])

    accounts_set = set()
    for i in accounts['values']:
        if i[0] not in accounts_reg_set:
            accounts_set.add(i[0])
    accounts_set.discard("User account id")

    for ac in accounts_set:
        # ac = "301301255"
        notifications_list = []
        notification_text = ""
        for j in range(len(accounts['values'])):
            if ac == accounts['values'][j][0]:
                notification_day = datetime(int(date_events['values'][j][0][0:4]), int(date_events['values'][j][0][5:7]), int(date_events['values'][j][0][8:10]), int(date_events['values'][j][0][11:13]), int(date_events['values'][j][0][14:16]), int(date_events['values'][j][0][17:19]))
                diff = datetime.now() - notification_day
                #x = str(diff).split("day")
                if str(diff).find("day") == -1:
                    notifications_list.append(descriptions['values'][j][0])
        notifications_set = set(notifications_list)
        if len(notifications_set) != 0:
            notification_text = "Notifications for today:"
            for new in notifications_set:
                count = 0
                for z in range(len(notifications_list)):
                    if new == notifications_list[z]:
                        count += 1
                text = new + " - " + str(count)
                notification_text = notification_text + "\n" + str(text)
            notification_text = notification_text + '\n\n' + 'All notifications can be viewed here:\n'+'https://app.de3.ru/dl/783bbb/s/51429a'
            url = f"https://api.telegram.org/bot{token}/sendMessage?chat_id={ac}&text={notification_text}"
            time.sleep(1)
            print(requests.get(url).json())
            print(notification_text)


check_news()
