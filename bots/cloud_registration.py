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

import apiclient
import openai
import httplib2
from oauth2client.service_account import ServiceAccountCredentials
from dotenv import load_dotenv

# Бот помогает регистрироваться на платформе (у простых вопроса) + регистрировать стартапы/идеи


SAMPLE_RANGE_NAME = 'A1:AA1000'

load_dotenv()
token = os.getenv('token_reg')
SAMPLE_SPREADSHEET_ID_input = os.getenv('SAMPLE_SPREADSHEET_ID_input')
CREDENTIALS_FILE = os.getenv('CREDENTIALS_FILE')
openai.api_key = os.getenv('openai.api_key')
# В этой строчке мы заводим бота и даем ему запомнить токен
bot = telebot.TeleBot(token)

users = {}
projects = {}
conversations = {}

# EMAIL_REGEX = re.compile(r"[^@]+@[^@]+\.[^@]+")
EMAIL_REGEX2 = re.compile(r"[^@]+@yandex.ru")
EMAIL_REGEX3 = re.compile(r"[^@]+@mail.ru")
EMAIL_REGEX4 = re.compile(r"[^@]+@gmail.com")


def chat_timeout(text):
    now = datetime.datetime.now()
    expired = filter(lambda x: (now - conversations[x]['timestamp']).seconds > 10800,
                     conversations.keys())
    for chat in expired:
        bot.send_message(text, 'Таймаут. Время на регистрацию составляет 3 часа')
        conversations.pop(chat)
        if users.get(chat):
            users[chat]['Timeout'] = 'Timeout'
            metrika_users_reg(chat)
            users.pop(chat)
        if projects.get(chat):
            projects[chat]['Timeout'] = 'Timeout'
            metrika_project_reg(chat)
            projects.pop(chat)
        # pprint.pprint(users)


def show_start_button(message, text, button):
    keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
    btn_1 = types.KeyboardButton(button)
    keyboard_markup.add(btn_1)
    question = text
    bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
    bot.register_next_step_handler(message, start)


# Пишем первую функцию, которая отвечает "Привет" на команду /start
# Все функции общения приложения с ТГ спрятаны в функции под @
@bot.message_handler(commands=['start'])
def say_hi(message):

    if check_id(message.from_user.id):
        #bot.send_message(message.chat.id, f'Здравствуйте!\n<i>Пояснение: Для регистрации в приложении напишите: /reg</i>', parse_mode='html')
        keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
        btn_1 = types.KeyboardButton('Регистрация')
        keyboard_markup.add(btn_1)
        question = f'Здравствуйте!\n<i>Пояснение: Для регистрации в приложении нажмите "Регистрация"</i>'
        bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
        bot.send_message(message.chat.id, f'Инструкция по регистрации\n https://youtu.be/xVaIEcH3Bao')
        bot.register_next_step_handler(message, start)
    else:
        keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
        btn_1 = types.KeyboardButton('Добавить стартап')
        keyboard_markup.add(btn_1)
        question = f'Здравствуйте!\n<i>Пояснение: Для регистрации проекта нажмите "Добавить стартап"</i>'
        bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
        bot.register_next_step_handler(message, start)


# @bot.message_handler(content_types=['voice'])
# def transcript(message):
#     # Функция, отправляющая текст в ответ на голосовое
#     filename = download_file(bot, message.voice.file_id)
#     text = recognize_speech(filename)
#     bot.send_message(message.chat.id, text)


@bot.message_handler(content_types=['text'])
def start(message):
    if message.text == '/reg_project' or message.text == 'Добавить стартап':
        if message.from_user.id in conversations:
            conversations.pop(message.from_user.id)
        conversations[message.from_user.id] = {
            'timestamp': datetime.datetime.now(),
            'chat_id': message.chat.id
        }
        if not check_id(message.from_user.id):
            chat_id = message.chat.id
            projects[chat_id] = {}
            account_id = message.from_user.id
            projects[chat_id]['Accounts ID'] = account_id
            metrika_project_reg(chat_id)
            keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
            btn_1 = types.KeyboardButton('Назад')
            btn_2 = types.KeyboardButton('Начать заново')
            keyboard_markup.add(btn_1, btn_2)
            question = f'Как называется ваш проект?\n<i>Пояснение: Так будет отображаться название проекта в приложении.</i>'
            bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
            bot.register_next_step_handler(message, get_description_project)  # следующий шаг – функция get_name
        else:
            show_start_button(message, f'Вам пока нельзя добавить проект!\n<i>Пояснение: Для добавления стартапа необходимо сначала зарегистрироваться в приложении, для этого нажмите "Регистрация"</i>', "Регистрация")

    elif message.text == '/reg' or message.text == 'Регистрация':
        if message.from_user.id in conversations:
            conversations.pop(message.from_user.id)
        conversations[message.from_user.id] = {
            'timestamp': datetime.datetime.now(),
            'chat_id': message.chat.id
        }
        if check_id(message.from_user.id):
            chat_id = message.chat.id
            users[chat_id] = {}
            account_id = message.from_user.id
            users[chat_id]['Accounts ID'] = account_id
            metrika_users_reg(chat_id)
            keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
            if message.from_user.first_name is not None and message.from_user.last_name is None:
                btn_0 = types.KeyboardButton(message.from_user.first_name)
                btn_1 = types.KeyboardButton('Назад')
                btn_2 = types.KeyboardButton('Начать заново')
                keyboard_markup.add(btn_0, btn_1, btn_2)
                question = f'Как вас зовут?\n<i>Пояснение: Так будет отображаться ваше имя в приложении. Нажмите на кнопку с вашим именем, если оно подходит, или введите другое.</i>'
            elif message.from_user.first_name is not None and message.from_user.last_name is not None:
                btn_0 = types.KeyboardButton(message.from_user.first_name + " " + message.from_user.last_name)
                btn_1 = types.KeyboardButton('Назад')
                btn_2 = types.KeyboardButton('Начать заново')
                keyboard_markup.add(btn_0, btn_1, btn_2)
                question = f'Как вас зовут?\n<i>Пояснение: Так будет отображаться ваше имя в приложении. Нажмите на кнопку с вашим именем, если оно подходит, или введите другое.</i>'
            else:
                btn_1 = types.KeyboardButton('Назад')
                btn_2 = types.KeyboardButton('Начать заново')
                keyboard_markup.add(btn_1, btn_2)
                question = f'Как вас зовут?\n<i>Пояснение: Так будет отображаться ваше имя в приложении.</i>'
            bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
            bot.register_next_step_handler(message, get_profi)
        else:
            bot.send_message(message.chat.id,
                             f'Вы уже зарегистрированы с почтой ' + return_exist_email(message.from_user.id) + '!\n<i>Пояснение: В данном приложении можно регистрироваться только 1 раз</i>',
                             parse_mode='html')
    elif message.text == '/help':
        bot.send_message(message.chat.id,
                         f'Напишите:\n/reg - для регистрации в приложении\n/reg_project - для добавления проекта (если вы уже зарегестрированы)\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>',
                         parse_mode='html')
    else:
        say_hi(message)
# --------------------------------------------------


def start_reg_project_back(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        name = projects[chat_id]['Name']
        keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
        btn_1 = types.KeyboardButton('Назад')
        btn_2 = types.KeyboardButton('Начать заново')
        keyboard_markup.add(btn_1, btn_2)
        question = f'Как называется ваш проект?\n<i>Ранее вы указали: {name}</i>'
        bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
        bot.register_next_step_handler(message, get_description_project)
    else:
        show_start_button(message,
                          f'Для добавления стартапа нажмите "Добавить стартап"',
                          "Добавить стартап")




def get_description_project(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            if check_project(message.text):
                name = message.text
                projects[chat_id]['Name'] = name
                metrika_project_reg(chat_id)
                keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
                btn_1 = types.KeyboardButton('Назад')
                btn_2 = types.KeyboardButton('Начать заново')
                keyboard_markup.add(btn_1, btn_2)
                question = f'Описание проекта. Чем вы занимаетесь?\n<i>Пояснение: Важно описать проект, какую проблему вы решаете. По данной информации можно осуществлять поиск в приложении.</i>'
                bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
                bot.register_next_step_handler(message, get_field_project)
            else:
                bot.send_message(message.chat.id,
                                 'Проект с таким названием уже зарегистрирован. Введите другое название или пришлите информацию о регистрации бренда/товарного знака - @mikhail_ianchikov', parse_mode='html')
                bot.register_next_step_handler(message, get_description_project)
        elif message.text == "Назад":
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали регистрацию!\n<i>Для добавления стартапа нажмите "Добавить стартап"</i>',
                              "Добавить стартап")
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали регистрацию!\n<i>Для добавления стартапа нажмите "Добавить стартап"</i>',
                              "Добавить стартап")
    else:
        show_start_button(message,
                          f'Для добавления стартапа нажмите "Добавить стартап"',
                          "Добавить стартап")


def get_description_project_back(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        description = projects[chat_id]['description']
        keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
        btn_1 = types.KeyboardButton('Назад')
        btn_2 = types.KeyboardButton('Начать заново')
        keyboard_markup.add(btn_1, btn_2)
        question = f'Описание проекта.\n<i>Ранее вы указали: {description}</i>'
        bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
        bot.register_next_step_handler(message, get_field_project)
    else:
        show_start_button(message,
                          f'Для добавления стартапа нажмите "Добавить стартап"',
                          "Добавить стартап")


def get_field_project(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            bot.send_message(message.chat.id,
                         f'<i>Пояснение: Во всех вопросах с выбором, если нет вашего варианта - вы можете вписать свой.</i>',
                         parse_mode='html')
            description = message.text
            projects[chat_id]['description'] = description
            metrika_project_reg(chat_id)
            keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
            btn_1 = types.KeyboardButton('IT (Информационные технологии)')
            btn_2 = types.KeyboardButton('FinTech (Финансовые технологии)')
            btn_3 = types.KeyboardButton('MedTech (Медицинские технологии)')
            btn_4 = types.KeyboardButton('EdTech (Образование + технологии)')
            btn_5 = types.KeyboardButton('FoodTech (Еда + технологии)')
            btn_6 = types.KeyboardButton('AgroTech (Сельское хозяйство + технологии)')
            btn_7 = types.KeyboardButton('RealTech (Недвижимость + технологии)')
            btn_8 = types.KeyboardButton('LegalTech (Юридические технологии)')
            btn_9 = types.KeyboardButton('AdTech (Рекламные технологии)')
            btn_10 = types.KeyboardButton('BioTech (Биотехнологии)')
            btn_11 = types.KeyboardButton('Назад')
            btn_12 = types.KeyboardButton('Начать заново')
            keyboard_markup.add(btn_1, btn_2, btn_3, btn_4, btn_5, btn_6, btn_7, btn_8, btn_9, btn_10, btn_11, btn_12)
            question = 'Укажите основную область вашего проекта'
            bot.send_message(message.chat.id, question, reply_markup=keyboard_markup)
            bot.register_next_step_handler(message, get_level_project)
        elif message.text == "Назад":
            start_reg_project_back(message)
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали регистрацию!\n<i>Для добавления стартапа нажмите "Добавить стартап"</i>',
                              "Добавить стартап")
    else:
        show_start_button(message,
                          f'Для добавления стартапа нажмите "Добавить стартап"',
                          "Добавить стартап")


def get_field_project_back(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        field = projects[chat_id]['field']
        keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
        btn_1 = types.KeyboardButton('IT (Информационные технологии)')
        btn_2 = types.KeyboardButton('FinTech (Финансовые технологии)')
        btn_3 = types.KeyboardButton('MedTech (Медицинские технологии)')
        btn_4 = types.KeyboardButton('EdTech (Образование + технологии)')
        btn_5 = types.KeyboardButton('FoodTech (Еда + технологии)')
        btn_6 = types.KeyboardButton('AgroTech (Сельское хозяйство + технологии)')
        btn_7 = types.KeyboardButton('RealTech (Недвижимость + технологии)')
        btn_8 = types.KeyboardButton('LegalTech (Юридические технологии)')
        btn_9 = types.KeyboardButton('AdTech (Рекламные технологии)')
        btn_10 = types.KeyboardButton('BioTech (Биотехнологии)')
        btn_11 = types.KeyboardButton('Назад')
        btn_12 = types.KeyboardButton('Начать заново')
        keyboard_markup.add(btn_1, btn_2, btn_3, btn_4, btn_5, btn_6, btn_7, btn_8, btn_9, btn_10, btn_11, btn_12)
        question = f'Укажите основную область вашего проекта.\n<i>Ранее вы указали: {field}</i>'
        bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
        bot.register_next_step_handler(message, get_level_project)
    else:
        show_start_button(message,
                          f'Для добавления стартапа нажмите "Добавить стартап"',
                          "Добавить стартап")


def get_level_project(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            field = message.text
            projects[chat_id]['field'] = field
            metrika_project_reg(chat_id)
            keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
            btn_1 = types.KeyboardButton('Идея')
            btn_2 = types.KeyboardButton('MVP')
            btn_3 = types.KeyboardButton('Первый доход')
            btn_4 = types.KeyboardButton('Масштабирование')
            btn_5 = types.KeyboardButton('Назад')
            btn_6 = types.KeyboardButton('Начать заново')
            keyboard_markup.add(btn_1, btn_2, btn_3, btn_4, btn_5, btn_6)
            question = 'Какая стадия проекта?'
            bot.send_message(message.chat.id, question, reply_markup=keyboard_markup)
            bot.register_next_step_handler(message, get_website_project)
        elif message.text == "Назад":
            get_description_project_back(message)
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали регистрацию!\n<i>Для добавления стартапа нажмите "Добавить стартап"</i>',
                              "Добавить стартап")
    else:
        show_start_button(message,
                          f'Для добавления стартапа нажмите "Добавить стартап"',
                          "Добавить стартап")


def get_level_project_back(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        level = projects[chat_id]['level']
        keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
        btn_1 = types.KeyboardButton('Идея')
        btn_2 = types.KeyboardButton('MVP')
        btn_3 = types.KeyboardButton('Первый доход')
        btn_4 = types.KeyboardButton('Масштабирование')
        btn_5 = types.KeyboardButton('Назад')
        btn_6 = types.KeyboardButton('Начать заново')
        keyboard_markup.add(btn_1, btn_2, btn_3, btn_4, btn_5, btn_6)
        question = f'Какая стадия проекта?\n<i>Ранее вы указали: {level}</i>'
        bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
        bot.register_next_step_handler(message, get_website_project)
    else:
        show_start_button(message,
                          f'Для добавления стартапа нажмите "Добавить стартап"',
                          "Добавить стартап")


def get_website_project(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            level = message.text
            projects[chat_id]['level'] = level
            metrika_project_reg(chat_id)
            keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
            btn_1 = types.KeyboardButton('Назад')
            btn_2 = types.KeyboardButton('Начать заново')
            keyboard_markup.add(btn_1, btn_2)
            question = f'Ссылка на сайт проекта\n<i>Пояснение: Если нет сайта, то на любой источник, где можно ознакомиться с проектом.</i>'
            bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
            bot.register_next_step_handler(message, get_date_project)
        elif message.text == "Назад":
            get_field_project_back(message)
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали регистрацию!\n<i>Для добавления стартапа нажмите "Добавить стартап"</i>',
                              "Добавить стартап")
    else:
        show_start_button(message,
                          f'Для добавления стартапа нажмите "Добавить стартап"',
                          "Добавить стартап")


def get_website_project_back(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        website = projects[chat_id]['website']
        keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
        btn_1 = types.KeyboardButton('Назад')
        btn_2 = types.KeyboardButton('Начать заново')
        keyboard_markup.add(btn_1, btn_2)
        question = f'Ссылка на сайт проекта.\n<i>Ранее вы указали: {website}</i>'
        bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
        bot.register_next_step_handler(message, get_date_project)
    else:
        show_start_button(message,
                          f'Для добавления стартапа нажмите "Добавить стартап"',
                          "Добавить стартап")


def get_date_project(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            website = message.text
            projects[chat_id]['website'] = website
            metrika_project_reg(chat_id)
            keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
            btn_1 = types.KeyboardButton('Назад')
            btn_2 = types.KeyboardButton('Начать заново')
            keyboard_markup.add(btn_1, btn_2)
            question = f'Введите год основания проекта.'
            bot.send_message(message.chat.id, question, reply_markup=keyboard_markup)
            bot.register_next_step_handler(message, get_market_project)
        elif message.text == "Назад":
            get_level_project_back(message)
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали регистрацию!\n<i>Для добавления стартапа нажмите "Добавить стартап"</i>',
                              "Добавить стартап")
    else:
        show_start_button(message,
                          f'Для добавления стартапа нажмите "Добавить стартап"',
                          "Добавить стартап")


def get_date_project_back(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        date = projects[chat_id]['date']
        keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
        btn_1 = types.KeyboardButton('Назад')
        btn_2 = types.KeyboardButton('Начать заново')
        keyboard_markup.add(btn_1, btn_2)
        question = f'Введите год основания проекта.\n<i>Ранее вы указали: {date}</i>'
        bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
        bot.register_next_step_handler(message, get_market_project)
    else:
        show_start_button(message,
                          f'Для добавления стартапа нажмите "Добавить стартап"',
                          "Добавить стартап")


def get_market_project(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            date = message.text
            projects[chat_id]['date'] = date
            metrika_project_reg(chat_id)
            keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
            btn_1 = types.KeyboardButton('B2C')
            btn_2 = types.KeyboardButton('B2B')
            btn_3 = types.KeyboardButton('B2G')
            btn_4 = types.KeyboardButton('С2C')
            btn_5 = types.KeyboardButton('Назад')
            btn_6 = types.KeyboardButton('Начать заново')
            keyboard_markup.add(btn_1, btn_2, btn_3, btn_4, btn_5, btn_6)
            question = f'Какой у вас бизнес?'
            bot.send_message(message.chat.id, question, reply_markup=keyboard_markup)
            bot.register_next_step_handler(message, get_law_project)
        elif message.text == "Назад":
            get_website_project_back(message)
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали регистрацию!\n<i>Для добавления стартапа нажмите "Добавить стартап"</i>',
                              "Добавить стартап")
    else:
        show_start_button(message,
                          f'Для добавления стартапа нажмите "Добавить стартап"',
                          "Добавить стартап")


def get_market_project_back(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        market = projects[chat_id]['market']
        keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
        btn_1 = types.KeyboardButton('B2C')
        btn_2 = types.KeyboardButton('B2B')
        btn_3 = types.KeyboardButton('B2G')
        btn_4 = types.KeyboardButton('С2C')
        btn_5 = types.KeyboardButton('Назад')
        btn_6 = types.KeyboardButton('Начать заново')
        keyboard_markup.add(btn_1, btn_2, btn_3, btn_4, btn_5, btn_6)
        question = f'Какой у вас бизнес?\n<i>Ранее вы указали: {market}</i>'
        bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
        bot.register_next_step_handler(message, get_market_project)
    else:
        show_start_button(message,
                          f'Для добавления стартапа нажмите "Добавить стартап"',
                          "Добавить стартап")


def get_law_project(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            market = message.text
            projects[chat_id]['market'] = market
            metrika_project_reg(chat_id)
            keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
            btn_1 = types.KeyboardButton('Нет')
            btn_2 = types.KeyboardButton('Самозанятый')
            btn_3 = types.KeyboardButton('ИП')
            btn_4 = types.KeyboardButton('ООО')
            btn_5 = types.KeyboardButton('НКО')
            btn_6 = types.KeyboardButton('ОАО')
            btn_7 = types.KeyboardButton('Назад')
            btn_8 = types.KeyboardButton('Начать заново')
            keyboard_markup.add(btn_1, btn_2, btn_3, btn_4, btn_5, btn_6, btn_7, btn_8)
            question = f'Есть ли у вас юридическое лицо? Выберите из указанного или впишите свой вариант.'
            bot.send_message(message.chat.id, question, reply_markup=keyboard_markup)
            bot.register_next_step_handler(message, get_money_project_yes_or_no)
        elif message.text == "Назад":
            get_date_project_back(message)
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали регистрацию!\n<i>Для добавления стартапа нажмите "Добавить стартап"</i>',
                              "Добавить стартап")
    else:
        show_start_button(message,
                          f'Для добавления стартапа нажмите "Добавить стартап"',
                          "Добавить стартап")


def get_law_project_back(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        law = projects[chat_id]['law']
        keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
        btn_1 = types.KeyboardButton('Нет')
        btn_2 = types.KeyboardButton('Самозанятый')
        btn_3 = types.KeyboardButton('ИП')
        btn_4 = types.KeyboardButton('ООО')
        btn_5 = types.KeyboardButton('НКО')
        btn_6 = types.KeyboardButton('ОАО')
        btn_7 = types.KeyboardButton('Назад')
        btn_8 = types.KeyboardButton('Начать заново')
        keyboard_markup.add(btn_1, btn_2, btn_3, btn_4, btn_5, btn_6, btn_7, btn_8)
        question = f'Есть ли у вас юридическое лицо?\n<i>Ранее вы указали: {law}</i>'
        bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
        bot.register_next_step_handler(message, get_money_project_yes_or_no)
    else:
        show_start_button(message,
                          f'Для добавления стартапа нажмите "Добавить стартап"',
                          "Добавить стартап")


def get_money_project_yes_or_no(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            law = message.text
            projects[chat_id]['law'] = law
            metrika_project_reg(chat_id)
            keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
            btn_1 = types.KeyboardButton('Да')
            btn_2 = types.KeyboardButton('Нет')
            btn_3 = types.KeyboardButton('Назад')
            btn_4 = types.KeyboardButton('Начать заново')
            keyboard_markup.add(btn_1, btn_2, btn_3, btn_4)
            question = f'Ищите ли деньги?'
            bot.send_message(message.chat.id, question, reply_markup=keyboard_markup)
            bot.register_next_step_handler(message, get_money_project)
        elif message.text == "Назад":
            get_market_project_back(message)
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали регистрацию!\n<i>Для добавления стартапа нажмите "Добавить стартап"</i>',
                              "Добавить стартап")
    else:
        show_start_button(message,
                          f'Для добавления стартапа нажмите "Добавить стартап"',
                          "Добавить стартап")


def get_money_project_yes_or_no_back(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        #money = projects[chat_id]['money']
        keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
        btn_1 = types.KeyboardButton('Да')
        btn_2 = types.KeyboardButton('Нет')
        btn_3 = types.KeyboardButton('Назад')
        btn_4 = types.KeyboardButton('Начать заново')
        keyboard_markup.add(btn_1, btn_2, btn_3, btn_4)
        question = f'Ищите ли деньги?'
        bot.send_message(message.chat.id, question, reply_markup=keyboard_markup)
        bot.register_next_step_handler(message, get_money_project)
    else:
        show_start_button(message,
                          f'Для добавления стартапа нажмите "Добавить стартап"',
                          "Добавить стартап")


def get_money_project(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            if message.text == 'Да':
                keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
                btn_1 = types.KeyboardButton('Назад')
                btn_2 = types.KeyboardButton('Начать заново')
                keyboard_markup.add(btn_1, btn_2)
                question = f'Расскажите сколько денег и для чего вам нужно?'
                bot.send_message(message.chat.id, question, reply_markup=keyboard_markup)
                bot.register_next_step_handler(message, get_end_project_full_info)
            else:
                get_end_project_full_info(message)
        elif message.text == "Назад":
            get_law_project_back(message)
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали регистрацию!\n<i>Для добавления стартапа нажмите "Добавить стартап"</i>',
                              "Добавить стартап")
    else:
        show_start_button(message,
                          f'Для добавления стартапа нажмите "Добавить стартап"',
                          "Добавить стартап")


def get_end_project_full_info(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            money = message.text
            projects[chat_id]['money'] = money
            metrika_project_reg(chat_id)
            name = projects[chat_id]['Name']
            description = projects[chat_id]['description']
            field = projects[chat_id]['field']
            level = projects[chat_id]['level']
            website = projects[chat_id]['website']
            date = projects[chat_id]['date']
            market = projects[chat_id]['market']
            law = projects[chat_id]['law']
            keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
            btn_0 = types.KeyboardButton('Всё верно')
            btn_1 = types.KeyboardButton('Назад')
            btn_2 = types.KeyboardButton('Начать заново')
            keyboard_markup.add(btn_0, btn_1, btn_2)
            question = f'Проверьте правильность данных\n\n<b>Название проекта:</b>\n<i>{name}</i>\n\n<b>Описание проекта:</b>\n<i>{description}</i>\n\n<b>Область проекта:</b>\n<i>{field}</i>\n\n<b>Уровень развития проекта:</b>\n<i>{level}</i>\n\n<b>Ссылка на проект:</b>\n<i>{website}</i>\n\n<b>Год основания проекта:</b>\n<i>{date}</i>\n\n<b>Рынок проекта:</b>\n<i>{market}</i>\n\n<b>Юридическая форма проекта:</b>\n<i>{law}</i>\n\n<b>Необходимые средства:</b>\n<i>{money}</i>'

            bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
            bot.register_next_step_handler(message, get_end_project)
        elif message.text == "Назад":
            get_money_project_yes_or_no_back(message)
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали регистрацию!\n<i>Для добавления стартапа нажмите "Добавить стартап"</i>',
                              "Добавить стартап")
    else:
        show_start_button(message,
                          f'Для добавления стартапа нажмите "Добавить стартап"',
                          "Добавить стартап")


@bot.message_handler(content_types=['text'])
def get_end_project(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            bot.send_message(message.chat.id,
                             f'Спасибо за регистрацию проекта, он добавится в течение 5 минут\n<i>Пояснение: Происходит синхронизация базы данных. </i> ',
                             parse_mode='html')
            current_time = datetime.datetime.now()
            projects[chat_id]['Reg time'] = str(current_time)
            metrika_project_reg(chat_id)
            add_project_reg(chat_id)
            bot.send_message(message.chat.id, f'Возвращайтесь на сайт https://app.de3.ru\n')
        elif message.text == "Назад":
            get_money_project_yes_or_no_back(message)
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали регистрацию!\n<i>Для добавления стартапа нажмите "Добавить стартап"</i>',
                              "Добавить стартап")
    else:
        show_start_button(message,
                          f'Для добавления стартапа нажмите "Добавить стартап"',
                          "Добавить стартап")


def add_project_reg(chat_id):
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
    response = service.spreadsheets().values().get(spreadsheetId=spreadsheetId, range="Projects_reg!A1:A").execute()
    number_sheet = "Projects_reg!A" + str(len(response['values']) + 1) + ':AA' + str(len(response['values']) + 1)
    project_reg = list(projects[chat_id].values())
    print(project_reg)
    sht = number_sheet
    results = service.spreadsheets().values().batchUpdate(spreadsheetId=spreadsheetId, body={
        "valueInputOption": "USER_ENTERED",
        # Данные воспринимаются, как вводимые пользователем (считается значение формул)
        "data": [
            {"range": number_sheet,
             "majorDimension": "ROWS",  # Сначала заполнять строки, затем столбцы
             "values": [project_reg]}
        ]
    }).execute()
    projects.pop(chat_id)
    print([project_reg])
    #data.clear()


def start_reg_back(message):
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in users:
        chat_id = message.chat.id
        name = users[chat_id]['Name']
        keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
        btn_1 = types.KeyboardButton('Назад')
        btn_2 = types.KeyboardButton('Начать заново')
        keyboard_markup.add(btn_1, btn_2)
        question = f'Как вас зовут?\n<i>Вы представились, как {name}</i>'
        bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
        bot.register_next_step_handler(message, get_profi)
    else:
        say_hi(message)


def get_profi(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in users:
        if message.text != "Назад" and message.text != "Начать заново":
            name = message.text
            users[chat_id]['Name'] = name
            metrika_users_reg(chat_id)
            keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
            btn_1 = types.KeyboardButton('Предприниматель')
            btn_2 = types.KeyboardButton('Эксперт/Наставник')
            btn_3 = types.KeyboardButton('Инвестор')
            btn_4 = types.KeyboardButton('Соискатель работы')
            btn_7 = types.KeyboardButton('Назад')
            btn_8 = types.KeyboardButton('Начать заново')
            keyboard_markup.add(btn_1, btn_2, btn_3, btn_4, btn_7, btn_8)
            question = f'Чем вы занимаетесь, {name}?'
            bot.send_message(message.chat.id, question, reply_markup=keyboard_markup)
            #bot.register_next_step_handler(message, get_description)
            bot.register_next_step_handler(message, get_email)
        elif message.text == "Назад":
            users.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали регистрацию!\n<i>Для регистрации в приложении нажмите "Регистрация"</i>',
                              "Регистрация")
        else:
            users.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали регистрацию!\n<i>Для регистрации в приложении нажмите "Регистрация"</i>',
                              "Регистрация")
    else:
        show_start_button(message,
                          f'Для регистрации в приложении нажмите "Регистрация"',
                          "Регистрация")


def get_profi_back(message):
    #pprint.pprint(users)
    #chat_id = message.chat.id

    #title = users[chat_id]['Title']
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in users:
        keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
        btn_1 = types.KeyboardButton('Предприниматель')
        btn_2 = types.KeyboardButton('Эксперт/Наставник')
        btn_3 = types.KeyboardButton('Инвестор')
        btn_4 = types.KeyboardButton('Соискатель работы')
        #btn_5 = types.KeyboardButton('Эксперт')
        #btn_6 = types.KeyboardButton('Предоставляю услуги')
        btn_7 = types.KeyboardButton('Назад')
        btn_8 = types.KeyboardButton('Начать заново')
        keyboard_markup.add(btn_1, btn_2, btn_3, btn_4, btn_7, btn_8)
        question = f'Чем вы занимаетесь? Выберите один из вариантов.'
        bot.send_message(message.chat.id, question, reply_markup=keyboard_markup)
        #bot.register_next_step_handler(message, get_description)
        bot.register_next_step_handler(message, get_email)
    else:
        show_start_button(message,
                          f'Для регистрации в приложении нажмите "Регистрация"',
                          "Регистрация")


def get_email(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in users:
        if message.text != "Предприниматель" and message.text != "Эксперт/Наставник" and message.text != "Инвестор" and message.text != "Соискатель работы" and message.text != "Назад" and message.text != "Начать заново":
            get_profi_back(message)
        else:
            if message.text != "Назад" and message.text != "Начать заново":
                #about = message.text
                #users[chat_id]['About'] = about
                title = message.text
                users[chat_id]['Title'] = title
                metrika_users_reg(chat_id)
                keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)

                btn_1 = types.KeyboardButton('Назад')
                btn_2 = types.KeyboardButton('Начать заново')
                keyboard_markup.add(btn_1, btn_2)
                question = f'Введите вашу почту на @yandex.ru, @mail.ru или @gmail.com\n<i>Пояснение: Необходима для получения кода доступа к приложению.</i>'
                bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
                bot.register_next_step_handler(message, get_end)
            elif message.text == "Назад":
                #get_profi_back(message)
                start_reg_back(message)
            else:
                users.pop(chat_id)
                show_start_button(message,
                                  f'Вы прервали регистрацию!\n<i>Для регистрации в приложении нажмите "Регистрация"</i>',
                                  "Регистрация")
    else:
        show_start_button(message,
                          f'Для регистрации в приложении нажмите "Регистрация"',
                          "Регистрация")


def get_email_back(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in users:
        email = users[chat_id]['Email']
        metrika_users_reg(chat_id)
        keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)

        btn_1 = types.KeyboardButton('Назад')
        btn_2 = types.KeyboardButton('Начать заново')
        keyboard_markup.add(btn_1, btn_2)
        question = f'Ввели не ту почту?\n<i>{email}</i>'
        bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
        bot.register_next_step_handler(message, get_end)
    else:
        show_start_button(message,
                          f'Для регистрации в приложении нажмите "Регистрация"',
                          "Регистрация")


def get_end(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in users:
        if message.text != "Назад" and message.text != "Начать заново":
            if not (EMAIL_REGEX2.match(message.text) or EMAIL_REGEX3.match(message.text) or EMAIL_REGEX4.match(message.text)):
                bot.send_message(message.chat.id, 'Email некорректный, введите почту @yandex.ru, @mail.ru или @gmail.com')
                bot.register_next_step_handler(message, get_end)
            elif not check_user(message.text):
                bot.send_message(message.chat.id,
                                 'Пользователь с данным email-ом зарегистрирован. Войдите под данным email-ом или введите другой email')
                bot.register_next_step_handler(message, get_end)
            else:
                email = message.text
                users[chat_id]['Email'] = email
                metrika_users_reg(chat_id)
                name = users[chat_id]['Name']
                title = users[chat_id]['Title']
                #about = users[chat_id]['About']
                email = users[chat_id]['Email']
                keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
                btn_0 = types.KeyboardButton('Всё верно')
                btn_1 = types.KeyboardButton('Назад')
                btn_2 = types.KeyboardButton('Начать заново')
                keyboard_markup.add(btn_0, btn_1, btn_2)
                question = f'Проверьте правильность данных\n\n<b>Ваше имя:</b>\n<i>{name}</i>\n\n<b>Ваш род деятельности:</b>\n<i>{title}</i>\n\n<b>Ваш email:</b>\n<i>{email}</i>' #,\nВаше описание: {about}

                bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
                bot.register_next_step_handler(message, get_end_success)

        elif message.text == "Назад":
            get_profi_back(message)
        else:
            users.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали регистрацию!\n<i>Для регистрации в приложении нажмите "Регистрация"</i>',
                              "Регистрация")

    else:
        show_start_button(message,
                          f'Для регистрации в приложении нажмите "Регистрация"',
                          "Регистрация")


def get_end_success(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in users:
        if message.text != "Назад" and message.text != "Начать заново":
            bot.send_message(message.chat.id,
                             f'Спасибо за регистрацию, ссылка придет в этот бот в течение 1.5 минуты\n<i>Пояснение: Происходит синхронизация базы данных. </i> ',
                             parse_mode='html')
            #now = datetime.now()
            #current_time = now.strftime("%H:%M:%S")
            current_time = datetime.datetime.now()
            users[chat_id]['Reg time'] = str(current_time)
            users[chat_id]['Allow push notifications'] = True
            users[chat_id]['About'] = "[Описание пользователя пусто...]"
            metrika_users_reg(chat_id)         
            users[chat_id]['Photo'] = "https://drive.google.com/file/d/1cm9lukY-DJaW7W2pPUyoNez5xGmKAfhz/view?usp=sharing"
            add_users_reg(chat_id)
            time.sleep(90)
            bot.send_message(message.chat.id,
                             f'Переходите на сайт https://app.de3.ru\n<i>Введите вашу почту, после этого полученный код, который на неё получите.</i>', parse_mode='html')

        elif message.text == "Назад":
            get_email_back(message)
        else:
            users.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали регистрацию!\n<i>Для регистрации в приложении нажмите "Регистрация"</i>',
                              "Регистрация")
    else:
        show_start_button(message,
                          f'Для регистрации в приложении нажмите "Регистрация"',
                          "Регистрация")

def add_users_reg(chat_id):
    
    # Читаем ключи из файла
    credentials = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE,
                                                                   ["https://www.googleapis.com/auth/spreadsheets",
                                                                    "https://www.googleapis.com/auth/drive"])

    httpAuth = credentials.authorize(httplib2.Http())  # Авторизуемся в системе
    service = apiclient.discovery.build('sheets', 'v4', http=httpAuth)  # Выбираем работу с таблицами и 4 версию API

    spreadsheetId = SAMPLE_SPREADSHEET_ID_input

    print('https://docs.google.com/spreadsheets/d/' + spreadsheetId)
    response = service.spreadsheets().values().get(spreadsheetId=spreadsheetId, range="Users_reg!E1:E").execute()
    number_sheet = "Users_reg!A" + str(len(response['values']) + 1) + ':AA' + str(len(response['values']) + 1)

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
    users.pop(chat_id)
    #data_reg.clear()

def check_user(email):  
    # Читаем ключи из файла
    credentials = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE,
                                                                   ["https://www.googleapis.com/auth/spreadsheets",
                                                                    "https://www.googleapis.com/auth/drive"])
    httpAuth = credentials.authorize(httplib2.Http())  # Авторизуемся в системе
    service = apiclient.discovery.build('sheets', 'v4', http=httpAuth)  # Выбираем работу с таблицами и 4 версию API
    spreadsheetId = SAMPLE_SPREADSHEET_ID_input

    print('https://docs.google.com/spreadsheets/d/' + spreadsheetId)
    response = service.spreadsheets().values().get(spreadsheetId=spreadsheetId, range="Users_reg!D1:D").execute()
    response_ac = service.spreadsheets().values().get(spreadsheetId=spreadsheetId, range="Users_reg!A1:A").execute()
    sheet_id = "1563078043"
    list_del = []
    for i in range(len(response['values'])):
        email2 = str(response['values'][i])[2:-2]
        #account = str(response_ac['values'][i])
        if email2 == email:
            if i < len(response_ac['values']):
                account = str(response_ac['values'][i])
                if account == '[]':
                    list_del.append(i)
                else:
                    return False
            else:
                request = {
                    "requests": [
                        {
                            "deleteDimension": {
                                "range": {
                                    "sheetId": sheet_id,
                                    "dimension": "ROWS",
                                    "startIndex": i,
                                    "endIndex": len(response['values'])
                                }
                            }
                        }
                    ]
                }
                res = service.spreadsheets().batchUpdate(body=request, spreadsheetId=spreadsheetId).execute()
    for j in reversed(list_del):
        del_line_table(service, sheet_id, spreadsheetId, j)
    return True

def return_exist_email(id):
    # Читаем ключи из файла
    credentials = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE,
                                                                   ["https://www.googleapis.com/auth/spreadsheets",
                                                                    "https://www.googleapis.com/auth/drive"])
    httpAuth = credentials.authorize(httplib2.Http())  # Авторизуемся в системе
    service = apiclient.discovery.build('sheets', 'v4', http=httpAuth)  # Выбираем работу с таблицами и 4 версию API
    spreadsheetId = SAMPLE_SPREADSHEET_ID_input

    print('https://docs.google.com/spreadsheets/d/' + spreadsheetId)
    response_email = service.spreadsheets().values().get(spreadsheetId=spreadsheetId, range="Users_reg!D1:D").execute()
    response = service.spreadsheets().values().get(spreadsheetId=spreadsheetId, range="Users_reg!A1:A").execute()
    for i in range(len(response['values'])):
        id2 = str(response['values'][i])[2:-2]
        if id2 == str(id):
            return str(response_email['values'][i])[2:-2]
    return "email not found"

def del_line_table(service, sheet_id, spreadsheetId, i):
    request = {
        "requests": [
            {
                "deleteDimension": {
                    "range": {
                        "sheetId": sheet_id,
                        "dimension": "ROWS",
                        "startIndex": i,
                        "endIndex": i + 1
                    }
                }
            }
        ]
    }
    res = service.spreadsheets().batchUpdate(body=request, spreadsheetId=spreadsheetId).execute()

def check_id(id):
    # Читаем ключи из файла
    credentials = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE,
                                                                   ["https://www.googleapis.com/auth/spreadsheets",
                                                                    "https://www.googleapis.com/auth/drive"])
    httpAuth = credentials.authorize(httplib2.Http())  # Авторизуемся в системе
    service = apiclient.discovery.build('sheets', 'v4', http=httpAuth)  # Выбираем работу с таблицами и 4 версию API
    spreadsheetId = SAMPLE_SPREADSHEET_ID_input

    print('https://docs.google.com/spreadsheets/d/' + spreadsheetId)
    response = service.spreadsheets().values().get(spreadsheetId=spreadsheetId, range="Users_reg!A1:A").execute()
    for i in range(len(response['values'])):
        id2 = str(response['values'][i])[2:-2]
        if id2 == str(id):
            return False
    return True

def check_project(name):
    # Читаем ключи из файла
    credentials = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE,
                                                                   ["https://www.googleapis.com/auth/spreadsheets",
                                                                    "https://www.googleapis.com/auth/drive"])
    httpAuth = credentials.authorize(httplib2.Http())  # Авторизуемся в системе
    service = apiclient.discovery.build('sheets', 'v4', http=httpAuth)  # Выбираем работу с таблицами и 4 версию API
    spreadsheetId = SAMPLE_SPREADSHEET_ID_input

    print('https://docs.google.com/spreadsheets/d/' + spreadsheetId)
    response = service.spreadsheets().values().get(spreadsheetId=spreadsheetId, range="Projects_reg!B1:B").execute()
    for i in range(len(response['values'])):
        name2 = str(response['values'][i])[2:-2]
        if name2.lower() == str(name).lower():
            return False
    return True


def metrika_users_reg(chat_id):
    # header = ['picture', 'link', 'title', 'date', 'description', 'full_description']

    # Читаем ключи из файла
    credentials = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE,
                                                                   ["https://www.googleapis.com/auth/spreadsheets",
                                                                    "https://www.googleapis.com/auth/drive"])

    httpAuth = credentials.authorize(httplib2.Http())  # Авторизуемся в системе
    service = apiclient.discovery.build('sheets', 'v4', http=httpAuth)  # Выбираем работу с таблицами и 4 версию API

    spreadsheetId = SAMPLE_SPREADSHEET_ID_input

    print('https://docs.google.com/spreadsheets/d/' + spreadsheetId)
    response = service.spreadsheets().values().get(spreadsheetId=spreadsheetId, range="Users_reg_metrika!A1:A").execute()
    number_sheet = "Users_reg_metrika!A" + str(len(response['values']) + 1) + ':AA' + str(len(response['values']) + 1)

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
    #data_reg.clear()

def metrika_project_reg(chat_id):
    # header = ['picture', 'link', 'title', 'date', 'description', 'full_description']

    # Читаем ключи из файла
    credentials = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE,
                                                                   ["https://www.googleapis.com/auth/spreadsheets",
                                                                    "https://www.googleapis.com/auth/drive"])

    httpAuth = credentials.authorize(httplib2.Http())  # Авторизуемся в системе
    service = apiclient.discovery.build('sheets', 'v4', http=httpAuth)  # Выбираем работу с таблицами и 4 версию API

    spreadsheetId = SAMPLE_SPREADSHEET_ID_input

    print('https://docs.google.com/spreadsheets/d/' + spreadsheetId)
    response = service.spreadsheets().values().get(spreadsheetId=spreadsheetId, range="Projects_reg_metrika!A1:A").execute()
    number_sheet = "Projects_reg_metrika!A" + str(len(response['values']) + 1) + ':AA' + str(len(response['values']) + 1)

    data_reg = list(projects[chat_id].values())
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


# Запускаем бота
bot.polling(non_stop=True)
