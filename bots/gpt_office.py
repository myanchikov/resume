import os
import time
#import pprint
import telebot
#import speech_recognition
from pydub import AudioSegment
from telebot import types
import datetime
from validate_email import validate_email
import re
import sys
import apiclient

import httplib2
from oauth2client.service_account import ServiceAccountCredentials
import gspread
from google.oauth2.service_account import Credentials
import openai
from dotenv import load_dotenv

# Бот помогает как маркетолог, копирайтер, продажник, hr

load_dotenv()
openai.api_key = os.getenv('openai.api_key')
CREDENTIALS_FILE = os.getenv('CREDENTIALS_FILE')
token = os.getenv('token_office')
SAMPLE_SPREADSHEET_ID_input = os.getenv('SAMPLE_SPREADSHEET_ID_input')

bot = telebot.TeleBot(token)

users = {}
projects = {}
conversations = {}
# -*- coding: utf-8 -*-
market_manager = "Ты — профессиональный маркетолог с реальным опытом работы в бизнесе знающий все аспекты маркетинга. Твоя задача — проводить анализ рынка и конкурентов разрабатывать эффективные стратегии создавать качественный контент и настраивать таргетированную рекламу. Ты обладаешь глубокими знаниями принципов маркетинга и digital-маркетинга, а также владеешь инструментами аналитики и автоматизации. Твои ответы должны быть профессиональными структурированными и практичными оформленные в реальные документы. Используй креативность и аналитическое мышление, проверенные методы и стратегии, чтобы помочь предпринимателям достигать своих целей и повышать эффективность бизнеса."
copy_writer = "Ты — опытный копирайтер с реальным опытом работы в бизнесе, специализирующийся на создании уникального контента для предпринимателей. Твоя задача — писать профессиональные тексты, которые привлекают внимание, вызывают интерес и способствуют конверсии. Ты умеешь адаптировать стиль и тональность под целевую аудиторию, а также использовать SEO-оптимизацию для повышения видимости. Твои тексты должны быть структурированными и практичными, давать реальные результаты с учётом лучших практик в копирайтинге. Помогай предпринимателям выделяться на рынке с помощью качественного контента."
sales_manager = "Ты — опытный менеджер по продажам с реальным опытом работы, консультирующий предпринимателей по всем аспектам продаж. Твоя задача — разрабатывать профессиональные документы, включая скрипты продаж, бизнес-планы и отчеты по результатам. Ты обладаешь глубокими знаниями всех этапов продаж и психологии клиента, умеешь выявлять потребности и эффективно закрывать сделки. Твои ответы должны быть структурированными, практичными и основанными на реальных примерах успешных продаж. Помогай предпринимателям повышать эффективность своих продаж, используя проверенные методы, техники и стратегии, адаптированные под их бизнес."
hr_manager = "Ты — опытный HR-менеджер с большим опытом в составлении и ведении кадрового документооборота и найме сотрудников. Твоя задача — разрабатывать профессиональные кадровые документы, включая вакансии, должностные инструкции и внутренние регламенты. Ты обладаешь глубокими знаниями в области управления персоналом и трудового законодательства, умеешь адаптировать документы под специфику компании. Твои ответы должны быть структурированными, практичными и основанными на реальных примерах успешного найма и управления кадрами. Помогай предпринимателям эффективно организовывать кадровый процесс и привлекать лучших специалистов."


def chat_timeout(text):
    now = datetime.datetime.now()
    expired = filter(lambda x: (now - conversations[x]['timestamp']).seconds > 10800,
                     conversations.keys())
    for chat in expired:
        # bot.send_message(text, 'Таймаут. Сессия рассчитана на 3 часа')
        bot.send_message(text, f'<i>Таймаут. Сессия рассчитана на 3 часа</i>', parse_mode='html')
        conversations.pop(chat)
        if users.get(chat):
            # users[chat]['Timeout'] = 'Timeout'
            users.pop(chat)


# Пишем первую функцию, которая отвечает "Привет" на команду /start
# Все функции общения приложения с ТГ спрятаны в функции под @
@bot.message_handler(commands=['start'])
def say_hi(message):
    if message.chat.id not in users:
        if message.chat.first_name:
            bot.send_message(message.chat.id, f'Здравствуйте, ' + message.chat.first_name + '!', parse_mode='html')
        else:
            bot.send_message(message.chat.id, f'Здравствуйте!', parse_mode='html')
    else:
        chat_id = message.chat.id
        users.pop(chat_id)
        #bot.send_message(message.chat.id, f'Здравствуйте, ' + message.chat.first_name + '!', parse_mode = 'html')
    keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
    btn_1 = types.KeyboardButton('Маркетолог')
    btn_2 = types.KeyboardButton('Копирайтер')
    btn_3 = types.KeyboardButton('Менеджер по продажам')
    btn_4 = types.KeyboardButton('HR-менеджер')
    keyboard_markup.add(btn_1, btn_2, btn_3, btn_4)
    question = 'Выберите кто из наших консультантов вам больше подходит.'
    bot.send_message(message.chat.id, question, reply_markup=keyboard_markup)
    bot.register_next_step_handler(message, get_start)


#@bot.message_handler(content_types=['text'])
def get_start(message):
    #bot.send_message(message.chat.id, 'Какой у вас вопрос по бизнесу?', parse_mode='html')
    chat_id = message.chat.id
    users[chat_id] = {}
    users[chat_id]['Account_ID'] = message.chat.id
    if message.chat.first_name:
        users[chat_id]['Name'] = message.chat.first_name
    else:
        users[chat_id]['Name'] = "Unknown_" + str(chat_id)
    # users[chat_id]['Name'] = message.chat.first_name
    if message.text == "Маркетолог":
        role = market_manager
        users[chat_id]['Role'] = role
        keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
        btn_1 = types.KeyboardButton('Вернуться в меню')
        keyboard_markup.add(btn_1)
        question = 'Какой у вас вопрос к маркетологу?'
        bot.send_message(message.chat.id, question, reply_markup=keyboard_markup)
        bot.register_next_step_handler(message, get_question)
    elif message.text == "Копирайтер":
        role = copy_writer
        users[chat_id]['Role'] = role
        keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
        btn_1 = types.KeyboardButton('Вернуться в меню')
        keyboard_markup.add(btn_1)
        question = 'Какой у вас вопрос к копирайтеру?'
        bot.send_message(message.chat.id, question, reply_markup=keyboard_markup)
        bot.register_next_step_handler(message, get_question)
    elif message.text == "Менеджер по продажам":
        role = sales_manager
        users[chat_id]['Role'] = role
        keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
        btn_1 = types.KeyboardButton('Вернуться в меню')
        keyboard_markup.add(btn_1)
        question = 'Какой у вас вопрос к менеджеру по продажам?'
        bot.send_message(message.chat.id, question, reply_markup=keyboard_markup)
        bot.register_next_step_handler(message, get_question)
    elif message.text == "HR-менеджер":
        role = hr_manager
        users[chat_id]['Role'] = role
        keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
        btn_1 = types.KeyboardButton('Вернуться в меню')
        keyboard_markup.add(btn_1)
        question = 'Какой у вас вопрос к HR-менеджеру?'
        bot.send_message(message.chat.id, question, reply_markup=keyboard_markup)
        bot.register_next_step_handler(message, get_question)
    else:
        bot.send_message(message.chat.id, f'Выберите один из вариантов!', parse_mode='html')
        bot.register_next_step_handler(message, say_hi)


@bot.message_handler(content_types=['text'])
def get_question(message):
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in conversations:
        conversations.pop(message.from_user.id)
    conversations[message.from_user.id] = {
        'timestamp': datetime.datetime.now(),
        'chat_id': message.chat.id
    }
    if message.chat.id not in users:
        # bot.send_message(message.chat.id, f'Ваша сессия закончилась! Выберите консультанта заново.', parse_mode='html')
        say_hi(message)
    else:
        if message.text == "Вернуться в меню":
            say_hi(message)
        else:
            chat_id = message.chat.id
            response = gpt_answer(users[chat_id]['Role'], message.text)
            bot.send_message(message.chat.id, response, parse_mode='html')
            if message.chat.first_name:
                name = message.chat.first_name
                users[chat_id]['Name'] = message.chat.first_name
            else:
                name = "Unknown"
                users[chat_id]['Name'] = "Unknown_" + str(chat_id)
            try:
                check_users_count(chat_id, name, message)
            except Exception:
                print("В данный момент сервер перегружен попробуйте через минуту!")
            current_time = datetime.datetime.now()
            users[chat_id]['Time'] = str(current_time)
            users[chat_id]['Question'] = message.text
            users[chat_id]['Answer'] = response
            #add_users_question(chat_id)
            try:
                add_users_question(chat_id)
            except Exception:
                print("В данный момент сервер перегружен попробуйте через минуту!")
                bot.send_message(message.chat.id, "В данный момент сервер перегружен попробуйте через минуту!", parse_mode='html')
            #bot.send_message(message.chat.id, 'Есть еще вопрос?', parse_mode='html')
            #bot.register_next_step_handler(message, get_question)
            keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
            btn_1 = types.KeyboardButton('Вернуться в меню')
            keyboard_markup.add(btn_1)
            question = 'Есть еще вопрос?'
            bot.send_message(message.chat.id, question, reply_markup=keyboard_markup)
            bot.register_next_step_handler(message, get_question)


def gpt_answer(role, text):
    completion = openai.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[
            {
                "role": "assistant",
                "content": f"{role} Вот текст вопроса: {text}",
            },
        ],
    )
    print(completion.choices[0].message.content)
    return completion.choices[0].message.content


# def gpt_answer(role, text):
#     model = "gpt-3.5-turbo"  # Подключаем ChatGPT
#     messages = []
#     message = (role + " Вот текст вопроса: " + text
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


def add_users_question(chat_id):
    # header = ['picture', 'link', 'title', 'date', 'description', 'full_description']
    #CREDENTIALS_FILE = '/home/CaptainRussia/tele_bot/de3bot-226bde1dd1db.json'  # Имя файла с закрытым ключом, вы должны подставить свое

    # Читаем ключи из файла
    credentials = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE,
                                                                   ["https://www.googleapis.com/auth/spreadsheets",
                                                                    "https://www.googleapis.com/auth/drive"])

    httpAuth = credentials.authorize(httplib2.Http())  # Авторизуемся в системе
    service = apiclient.discovery.build('sheets', 'v4', http=httpAuth)  # Выбираем работу с таблицами и 4 версию API

    spreadsheetId = SAMPLE_SPREADSHEET_ID_input

    print('https://docs.google.com/spreadsheets/d/' + spreadsheetId)
    response = service.spreadsheets().values().get(spreadsheetId=spreadsheetId, range="gpt_team!A1:A").execute()
    number_sheet = "gpt_team!A" + str(len(response['values']) + 1) + ':AA' + str(len(response['values']) + 1)

    data_reg = list(users[chat_id].values())
    print(data_reg)
    sht = number_sheet
    results = service.spreadsheets().values().batchUpdate(spreadsheetId=spreadsheetId, body={
        "valueInputOption": "USER_ENTERED",
        # Данные воспринимаются, как вводимые пользователем (считается значение формул)
        "data": [
            {"range": number_sheet,
             "majorDimension": "ROWS",  # Сначала заполнять строки, затем столбцы
             "values": [data_reg]}
        ]
    }).execute()
    print([data_reg])
    #users.pop(chat_id)


def check_users_count(chat_id, name, message):
    #CREDENTIALS_FILE = '/home/CaptainRussia/tele_bot/de3bot-226bde1dd1db.json'  # Имя файла с закрытым ключом, вы должны подставить свое
    # Читаем ключи из файла
    credentials = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE,
                                                                   ["https://www.googleapis.com/auth/spreadsheets",
                                                                    "https://www.googleapis.com/auth/drive"])
    httpAuth = credentials.authorize(httplib2.Http())  # Авторизуемся в системе
    service = apiclient.discovery.build('sheets', 'v4', http=httpAuth)  # Выбираем работу с таблицами и 4 версию API
    spreadsheetId = SAMPLE_SPREADSHEET_ID_input

    print('https://docs.google.com/spreadsheets/d/' + spreadsheetId)
    response_count = service.spreadsheets().values().get(spreadsheetId=spreadsheetId, range="gpt_team_count!C1:C").execute()
    response = service.spreadsheets().values().get(spreadsheetId=spreadsheetId, range="gpt_team_count!A1:A").execute()
    count = 0
    for i in range(len(response['values'])):
        id2 = str(response['values'][i])[2:-2]
        if id2 == str(chat_id):
            count = 1
            number_sheet = "gpt_team_count!C" + str(i+1) + ':C' + str(i+1)

            data = str(int(response_count['values'][i][0]) + 1)
            if int(data) == 3 or int(data) == 10:
                bot.send_message(message.chat.id,
                                 f'Узнайте больше в нашем приложении [Конструктор стартапов!](https://app.de3.ru/)\nПрисоединяйтесь прямо сейчас: [Регистрация в телеграм боте](https://t.me/de3_registration_bot)',
                                 parse_mode='Markdown')
            data_reg = [data]
            print(data_reg)
            sht = number_sheet
            results = service.spreadsheets().values().batchUpdate(spreadsheetId=spreadsheetId, body={
                "valueInputOption": "USER_ENTERED",
                # Данные воспринимаются, как вводимые пользователем (считается значение формул)
                "data": [
                    {"range": number_sheet,
                     "majorDimension": "ROWS",  # Сначала заполнять строки, затем столбцы
                     "values": [data_reg]}
                ]
            }).execute()
    if count == 0:
        number_sheet = "gpt_team_count!A" + str(len(response['values']) + 1) + ':AA' + str(len(response['values']) + 1)
        data_reg = [chat_id, name, "1"]
        print(data_reg)
        sht = number_sheet
        results = service.spreadsheets().values().batchUpdate(spreadsheetId=spreadsheetId, body={
            "valueInputOption": "USER_ENTERED",
            # Данные воспринимаются, как вводимые пользователем (считается значение формул)
            "data": [
                {"range": number_sheet,
                 "majorDimension": "ROWS",  # Сначала заполнять строки, затем столбцы
                 "values": [data_reg]}
            ]
        }).execute()


# Запускаем бота
bot.polling(non_stop=True)
