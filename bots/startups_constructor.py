import os
import time
import telebot
from telebot import types
import datetime
import re
import apiclient
import httplib2
from oauth2client.service_account import ServiceAccountCredentials
from de3_pdf import html2pdf
from accels_for_idea import collect_tags
import openai
from openai import OpenAI
from dotenv import load_dotenv
import requests
from use_google_api import idea_upload_pdf, idea_upload_logo

# Бот создает одностраничник для стартапа
# Попробовать бота https://t.me/DE3_AI_Constructor_bot
SAMPLE_RANGE_NAME = 'A1:AA1000'

load_dotenv()
token = os.getenv('token_constructor')
SAMPLE_SPREADSHEET_ID_input = os.getenv('SAMPLE_SPREADSHEET_ID_input')
CREDENTIALS_FILE = os.getenv('CREDENTIALS_FILE')
openai.api_key = os.getenv('openai.api_key')
# В этой строчке мы заводим бота и даем ему запомнить токен
bot = telebot.TeleBot(token)

users = {}
projects = {}
conversations = {}


def chat_timeout(text):
    now = datetime.datetime.now()
    expired = filter(lambda x: (now - conversations[x]['timestamp']).seconds > 10800,
                     conversations.keys())
    for chat in expired:
        bot.send_message(text, f'<i>Таймаут. Время на описание идеи составляет 3 часа</i>', parse_mode='html')
        conversations.pop(chat)
        if projects.get(chat):
            projects[chat]['Timeout'] = 'Timeout'
            metrika_idea_reg(chat)
            projects.pop(chat)


def download_photo(message):
    file_id = message.photo[-1].file_id  # Берем файл с максимальным разрешением
    file_info = bot.get_file(file_id)
    file_url = f"https://api.telegram.org/file/bot{token}/{file_info.file_path}"
    return file_url


def download_photo_google_drive(message):
    file_id = message.photo[-1].file_id  # Берем файл с максимальным разрешением
    file_info = bot.get_file(file_id)
    downloaded_file = bot.download_file(file_info.file_path)
    chat_id = message.chat.id
    name = projects[chat_id]['Name'] + ".jpg"
    with open(name, 'wb') as f:
        f.write(downloaded_file)
    file_url = idea_upload_logo(name)
    return file_url


def download_generation_photo_google_drive(message, url):
    chat_id = message.chat.id
    name = projects[chat_id]['Name'] + ".jpg"
    downloaded_file = requests.get(url).content
    with open(name, 'wb') as handler:
        handler.write(downloaded_file)
    file_url = idea_upload_logo(name)
    return file_url


def show_start_button(message, text):
    keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
    btn_1 = types.KeyboardButton('Начать заполнение')
    keyboard_markup.add(btn_1)
    question = text
    bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
    bot.register_next_step_handler(message, start)


@bot.message_handler(commands=['start'])
def say_hi(message):
    show_start_button(message,
                      f'Всего 9 вопросов и вы получите pdf-файл вашей идеи!\n<i>Нажмите "Начать заполнение" </i>')


@bot.message_handler(content_types=['text'])
def start(message):
    if message.text == '/idea' or message.text == 'Начать заполнение':
        if message.from_user.id in conversations:
            conversations.pop(message.from_user.id)
        conversations[message.from_user.id] = {
            'timestamp': datetime.datetime.now(),
            'chat_id': message.chat.id
        }
        chat_id = message.chat.id
        projects[chat_id] = {}
        account_id = message.from_user.id
        projects[chat_id]['Accounts ID'] = account_id
        metrika_idea_reg(chat_id)
        keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
        btn_1 = types.KeyboardButton('Назад')
        btn_2 = types.KeyboardButton('Начать заново')
        keyboard_markup.add(btn_1, btn_2)
        question = f'Как называется <b>ваш проект?</b>\n<i>Пояснение: Так будет отображаться название проекта</i>'
        bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
        bot.register_next_step_handler(message, get_problem)
    else:
        show_start_button(message, f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def start_reg_idea_back(message):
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
        question = f'Как называется <b>ваш проект?</b>\n<i>Ранее вы указали: {name}</i>'
        bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
        bot.register_next_step_handler(message, get_problem)
    else:
        show_start_button(message, f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_problem(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            projects[chat_id]['Name'] = message.text
            metrika_idea_reg(chat_id)
            keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
            btn_1 = types.KeyboardButton('Назад')
            btn_2 = types.KeyboardButton('Начать заново')
            keyboard_markup.add(btn_1, btn_2)
            question = f'Какую <b>проблему</b> вы решаете?\n<i>Пояснение: Опишите боль или потребность целевой аудитории, которая будет решена вашим продуктом или услугой.</i>'
            bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
            bot.register_next_step_handler(message, get_gpt_problem_yes_no)
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали заполнение!\nНажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')
    else:
        show_start_button(message, f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_problem_back(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        problem = projects[chat_id]['Problem']
        keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
        btn_1 = types.KeyboardButton('Назад')
        btn_2 = types.KeyboardButton('Начать заново')
        keyboard_markup.add(btn_1, btn_2)
        question = f'<b>Описание проблемы</b>. Ранее вы указали:\n<i>{problem}</i>'
        bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
        bot.register_next_step_handler(message, get_solution)
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_gpt_problem_yes_no(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            projects[chat_id]['Problem'] = message.text
            metrika_idea_reg(chat_id)
            keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
            btn_1 = types.KeyboardButton('Да, хочу!')
            btn_2 = types.KeyboardButton('Нет, спасибо.')
            keyboard_markup.add(btn_1, btn_2)
            question = f'Хотите улучшить <b>описание проблемы</b> с помощью нашего "ИИ-Ассистента?". Ранее вы указали:\n<i>{message.text}</i>'
            bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
            bot.register_next_step_handler(message, get_gpt_problem)
        elif message.text == "Назад":
            start_reg_idea_back(message)
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали заполнение!\nНажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_gpt_problem(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Нет, спасибо.":
            answer = gpt_answer("проблемы", projects[chat_id]['Problem'])
            bot.send_message(message.chat.id, f'<i>Подправьте, если нужно, этот текст. Скопируйте и отправьте мне:</i>', parse_mode='html')
            bot.send_message(message.chat.id, f'{answer}', parse_mode='html')
            bot.register_next_step_handler(message, get_solution)
        else:
            get_solution(message)
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_solution(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            if message.text != "Нет, спасибо.":
                projects[chat_id]['Problem'] = message.text
                metrika_idea_reg(chat_id)
            keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
            btn_1 = types.KeyboardButton('Назад')
            btn_2 = types.KeyboardButton('Начать заново')
            keyboard_markup.add(btn_1, btn_2)
            question = f'Какое <b>решение проблемы</b> вы предлагаете?\n<i>Пояснение: Кратко расскажите о вашем продукте или услуге, что делает ваше предложение уникальным.</i>'
            bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
            bot.register_next_step_handler(message, get_gpt_solution_yes_no)
        elif message.text == "Назад":
            start_reg_idea_back(message)
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали заполнение!\nНажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_solution_back(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        solution = projects[chat_id]['Solution']
        keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
        btn_1 = types.KeyboardButton('Назад')
        btn_2 = types.KeyboardButton('Начать заново')
        keyboard_markup.add(btn_1, btn_2)
        question = f'Какое <b>решение проблемы</b> вы предлагаете? Ранее вы указали:\n<i>{solution}</i>'
        bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
        bot.register_next_step_handler(message, get_status)
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_gpt_solution_yes_no(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            projects[chat_id]['Solution'] = message.text
            metrika_idea_reg(chat_id)
            keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
            btn_1 = types.KeyboardButton('Да, хочу!')
            btn_2 = types.KeyboardButton('Нет, спасибо.')
            keyboard_markup.add(btn_1, btn_2)
            question = f'Хотите улучшить <b>описание решения</b> с помощью нашего "ИИ-Ассистента?". Ранее вы указали:\n<i>{message.text}</i>'
            bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
            bot.register_next_step_handler(message, get_gpt_solution)
        elif message.text == "Назад":
            get_problem_back(message)
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали заполнение!\nНажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_gpt_solution(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Нет, спасибо.":
            answer = gpt_answer("решения проблемы", projects[chat_id]['Solution'])
            bot.send_message(message.chat.id, f'<i>Подправьте, если нужно, этот текст. Скопируйте и отправьте мне:</i>', parse_mode='html')
            bot.send_message(message.chat.id, f'{answer}', parse_mode='html')
            bot.register_next_step_handler(message, get_status)
        else:
            get_status(message)
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_status(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            if message.text != "Нет, спасибо.":
                projects[chat_id]['Solution'] = message.text
                metrika_idea_reg(chat_id)
            keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
            btn_1 = types.KeyboardButton('Назад')
            btn_2 = types.KeyboardButton('Начать заново')
            keyboard_markup.add(btn_1, btn_2)
            question = f'На какой <b>стадии разработки</b> находится проект?\n<i>Пояснение: Укажите, что уже сделано: прототип, готовый продукт, первые клиенты и т.д.</i>'
            bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
            bot.register_next_step_handler(message, get_gpt_status_yes_no)
        elif message.text == "Назад":
            get_problem_back(message)
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали заполнение!\nНажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_status_back(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        status = projects[chat_id]['Status']
        keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
        btn_1 = types.KeyboardButton('Назад')
        btn_2 = types.KeyboardButton('Начать заново')
        keyboard_markup.add(btn_1, btn_2)
        question = f'На какой <b>стадии разработки</b> находится проект? Ранее вы указали:\n<i>{status}</i>'
        bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
        bot.register_next_step_handler(message, get_team)
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_gpt_status_yes_no(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            projects[chat_id]['Status'] = message.text
            metrika_idea_reg(chat_id)
            keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
            btn_1 = types.KeyboardButton('Да, хочу!')
            btn_2 = types.KeyboardButton('Нет, спасибо.')
            keyboard_markup.add(btn_1, btn_2)
            question = f'Хотите улучшить описание <b>текущего состояния</b> с помощью нашего "ИИ-Ассистента?". Ранее вы указали:\n<i>{message.text}</i>'
            bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
            bot.register_next_step_handler(message, get_gpt_status)
        elif message.text == "Назад":
            get_solution_back(message)
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали заполнение!\nНажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_gpt_status(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Нет, спасибо.":
            answer = gpt_answer("текущей стадии", "название стартапа - " + projects[chat_id]['Name'] + ", стадия - " + projects[chat_id]['Status'])
            bot.send_message(message.chat.id, f'<i>Подправьте, если нужно, этот текст. Скопируйте и отправьте мне:</i>', parse_mode='html')
            bot.send_message(message.chat.id, f'{answer}', parse_mode='html')
            bot.register_next_step_handler(message, get_team)
        else:
            get_team(message)
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_team(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            if message.text != "Нет, спасибо.":
                projects[chat_id]['Status'] = message.text
                metrika_idea_reg(chat_id)
            keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
            btn_1 = types.KeyboardButton('Назад')
            btn_2 = types.KeyboardButton('Начать заново')
            keyboard_markup.add(btn_1, btn_2)
            question = f'Есть ли <b>команда</b>? Если, да то сколько человек?\n<i>Пояснение: Если нет, то напишите кто вам нужен.</i>'
            bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
            bot.register_next_step_handler(message, get_gpt_team_yes_no)
        elif message.text == "Назад":
            get_solution_back(message)
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали заполнение!\nНажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_team_back(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        team = projects[chat_id]['Team']
        keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
        btn_1 = types.KeyboardButton('Назад')
        btn_2 = types.KeyboardButton('Начать заново')
        keyboard_markup.add(btn_1, btn_2)
        question = f'Есть ли <b>команда</b>? Если, да то сколько человек? Ранее вы указали:\n<i>{team}</i>'
        bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
        bot.register_next_step_handler(message, get_investment)
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_gpt_team_yes_no(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            projects[chat_id]['Team'] = message.text
            metrika_idea_reg(chat_id)
            keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
            btn_1 = types.KeyboardButton('Да, хочу!')
            btn_2 = types.KeyboardButton('Нет, спасибо.')
            keyboard_markup.add(btn_1, btn_2)
            question = f'Хотите улучшить <b>описание команды</b> с помощью нашего "ИИ-Ассистента?". Ранее вы указали:\n<i>{message.text}</i>'
            bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
            bot.register_next_step_handler(message, get_gpt_team)
        elif message.text == "Назад":
            get_status_back(message)
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали заполнение!\nНажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_gpt_team(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Нет, спасибо.":
            answer = gpt_answer("команды", projects[chat_id]['Team'])
            bot.send_message(message.chat.id, f'<i>Подправьте, если нужно, этот текст. Скопируйте и отправьте мне:</i>', parse_mode='html')
            bot.send_message(message.chat.id, f'{answer}', parse_mode='html')
            bot.register_next_step_handler(message, get_investment)
        else:
            get_investment(message)
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_investment(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            if message.text != "Нет, спасибо.":
                projects[chat_id]['Team'] = message.text
                metrika_idea_reg(chat_id)
            keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
            btn_1 = types.KeyboardButton('Назад')
            btn_2 = types.KeyboardButton('Начать заново')
            keyboard_markup.add(btn_1, btn_2)
            question = f'Сколько <b>нужно денег</b> и на что?\n<i>Пояснение: Инвестиционный запрос.</i>'
            bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
            bot.register_next_step_handler(message, get_gpt_investment_yes_no)
        elif message.text == "Назад":
            get_status_back(message)
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали заполнение!\nНажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_investment_back(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        investment = projects[chat_id]['Investment']
        keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
        btn_1 = types.KeyboardButton('Назад')
        btn_2 = types.KeyboardButton('Начать заново')
        keyboard_markup.add(btn_1, btn_2)
        question = f'Какое <b>финансирование</b> вам необходимо? Ранее вы указали:\n<i>{investment}</i>'
        bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
        bot.register_next_step_handler(message, get_gpt_name_yes_no)
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_gpt_investment_yes_no(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            projects[chat_id]['Investment'] = message.text
            metrika_idea_reg(chat_id)
            keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
            btn_1 = types.KeyboardButton('Да, хочу!')
            btn_2 = types.KeyboardButton('Нет, спасибо.')
            keyboard_markup.add(btn_1, btn_2)
            question = f'Хотите улучшить <b>запрос на финансирование</b> с помощью нашего "ИИ-Ассистента?". Ранее вы указали:\n<i>{message.text}</i>'
            bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
            bot.register_next_step_handler(message, get_gpt_investment)
        elif message.text == "Назад":
            get_team_back(message)
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали заполнение!\nНажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_gpt_investment(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Нет, спасибо.":
            answer = gpt_answer("запроса на финансирование", projects[chat_id]['Investment'])
            bot.send_message(message.chat.id, f'<i>Подправьте, если нужно, этот текст. Скопируйте и отправьте мне:</i>', parse_mode='html')
            bot.send_message(message.chat.id, f'{answer}', parse_mode='html')
            bot.register_next_step_handler(message, get_gpt_name_yes_no)
        else:
            get_gpt_name_yes_no(message)
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_gpt_name_yes_no(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            if message.text != "Нет, спасибо.":
                projects[chat_id]['Investment'] = message.text
                metrika_idea_reg(chat_id)
            keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
            btn_1 = types.KeyboardButton('Да, хочу!')
            btn_2 = types.KeyboardButton('Нет, спасибо.')
            keyboard_markup.add(btn_1, btn_2)
            question = f'Хотите улучшить <b>название стартапа</b> с помощью нашего "ИИ-Ассистента?". Ранее вы указали:\n<i>{projects[chat_id]["Name"]}</i>'
            bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
            bot.register_next_step_handler(message, get_gpt_name)
        elif message.text == "Назад":
            get_investment_back(message)
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали заполнение!\nНажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_gpt_name(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Нет, спасибо.":
            answer = gpt_name(projects[chat_id]['Name'])
            bot.send_message(message.chat.id, f'<i>Выберите название, или оставьте своё. Скопируйте/Напечатайте и отправьте мне:</i>', parse_mode='html')
            bot.send_message(message.chat.id, f'{answer}', parse_mode='html')
            bot.register_next_step_handler(message, get_gpt_description)
        else:
            get_gpt_description(message)
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_gpt_description(message):
    chat_id = message.chat.id
    description = gpt_short_description(projects[chat_id]['Solution'])
    projects[chat_id]['Description'] = description
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            if message.text != "Нет, спасибо.":
                projects[chat_id]['Name'] = message.text
                metrika_idea_reg(chat_id)
            keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
            btn_1 = types.KeyboardButton('Сохранить описание')
            btn_2 = types.KeyboardButton('Назад')
            keyboard_markup.add(btn_1, btn_2)
            question = f'Мы создали <b>краткое описание стартапа</b> с помощью нашего "ИИ-Ассистента?".\n<i>{description}\n\nЕсли нравится, то нажмите "Сохранить описание". Если нет, то введите собственное краткое описание (не более 15 слов)</i>'
            bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
            bot.register_next_step_handler(message, get_gpt_check_description)
        elif message.text == "Назад":
            get_investment_back(message)
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали заполнение!\nНажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_gpt_check_description(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            if message.text != "Сохранить описание":
                len_msg = message.text.split()
                if len(len_msg) > 15:
                    bot.send_message(message.chat.id, 'Ошибка! Краткое описание состоит из более 15 слов!\nПопробуйте еще раз!')
                    get_gpt_description_mistake(message)
                else:
                    projects[chat_id]['Description'] = message.text
                    metrika_idea_reg(chat_id)
                    get_gpt_logo_yes_no(message)
            else:
                bot.send_message(message.chat.id, 'Краткое описание сохранено!')
                get_gpt_logo_yes_no(message)
        elif message.text == "Назад":
            get_investment_back(message)
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали заполнение!\nНажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_gpt_description_mistake(message):
    chat_id = message.chat.id
    description = projects[chat_id]['Description']
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
        btn_1 = types.KeyboardButton('Сохранить описание')
        btn_2 = types.KeyboardButton('Назад')
        keyboard_markup.add(btn_1, btn_2)
        question = f'Мы создали <b>краткое описание стартапа</b> с помощью нашего "ИИ-Ассистента?".\n<i>{description}\n\nЕсли нравится, то нажмите "Сохранить описание". Если нет, то введите собственное краткое описание (не более 15 слов)</i>'
        bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
        bot.register_next_step_handler(message, get_gpt_check_description)
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_gpt_logo_yes_no(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            if message.text != "Сохранить описание":
                projects[chat_id]['Description'] = message.text
                metrika_idea_reg(chat_id)
            keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
            btn_1 = types.KeyboardButton('Да, хочу!')
            btn_2 = types.KeyboardButton('Нет, спасибо.')
            btn_3 = types.KeyboardButton('Загружу свой!')
            keyboard_markup.add(btn_1, btn_2, btn_3)
            question = f'Хотите создать <b>логотип стартапа</b> с помощью нашего "ИИ-Ассистента" или у вас уже есть свой?'
            bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
            bot.register_next_step_handler(message, get_gpt_logo)
        elif message.text == "Назад":
            get_investment_back(message)
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали заполнение!\nНажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_gpt_logo(message):
    chat_id = message.chat.id
    description = projects[chat_id]['Description']
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        projects[chat_id]['Logo'] = "https://static.tildacdn.com/tild3439-6563-4838-a361-323836366239/create-an-illustrati.svg"
        if message.text != "Нет, спасибо." and message.text != "Загружу свой!":
            bot.send_message(message.chat.id,
                             f'Мы вам создаём логотип!\n<i>Надеюсь он вам понравится</i>',
                             parse_mode='html')
            answer = gpt_picture(message, description)
            projects[chat_id]['Logo'] = answer
            projects[chat_id]['Logo_google'] = download_generation_photo_google_drive(message, answer)
            get_end(message)
        elif message.text == "Загружу свой!":
            msg = bot.send_message(message.chat.id, f'Отправьте мне <b>логотип</b>.\n<i>Пояснение: изображение должно быть квадратным</i>', parse_mode='html')
            bot.register_next_step_handler(msg, ticket_get_photo)
        else:
            get_end(message)
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def ticket_get_photo(message):
    chat_id = message.chat.id
    if message.content_type == 'photo':
        url = download_photo(message)
        projects[chat_id]['Logo'] = url
        url2 = download_photo_google_drive(message)
        projects[chat_id]['Logo_google'] = url2
        get_end(message)
    else:  # запрашиваем ещё раз, если не фото
        msg = bot.send_message(message.chat.id, 'Ошибка, файл не распознан, как картинка! Отправьте мне логотип в формате jpeg или png.')
        bot.register_next_step_handler(msg, ticket_get_photo)


def get_end(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            # if message.text != "Нет, спасибо.":
            #     projects[chat_id]['Logo'] = message.text
            #     metrika_idea_reg(chat_id)
            name = projects[chat_id]['Name']
            problem = projects[chat_id]['Problem']
            solution = projects[chat_id]['Solution']
            status = projects[chat_id]['Status']
            team = projects[chat_id]['Team']
            investment = projects[chat_id]['Investment']
            description = projects[chat_id]['Description']
            keyboard_markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True, row_width=2)
            btn_0 = types.KeyboardButton('Всё верно')
            btn_1 = types.KeyboardButton('Назад')
            btn_2 = types.KeyboardButton('Начать заново')
            keyboard_markup.add(btn_0, btn_1, btn_2)
            question = f'Проверьте правильность данных\n<b>Название проекта:</b>\n<i>{name}</i>\n\n<b>Краткое описание:</b>\n<i>{description}</i>\n\n<b>Проблема:</b>\n<i>{problem}</i>\n\n<b>Решение:</b>\n<i>{solution}</i>\n\n<b>Текущее состояние:</b>\n<i>{status}</i>\n\n<b>Команда:</b>\n<i>{team}</i>\n\n<b>Инвестиции:</b>\n<i>{investment}</i>'

            bot.send_message(message.chat.id, question, parse_mode='html', reply_markup=keyboard_markup)
            bot.register_next_step_handler(message, get_end_project)
        elif message.text == "Назад":
            get_investment_back(message)
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали заполнение!\nНажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def get_end_project(message):
    chat_id = message.chat.id
    try:
        chat_timeout(message.chat.id)
    except Exception:
        print("Сработал таймаут!")
    if message.from_user.id in projects:
        if message.text != "Назад" and message.text != "Начать заново":
            bot.send_message(message.chat.id,
                             f'Спасибо за регистрацию идею, в течение 1 минуты сформируется "One-pager"\n<i>Пояснение: Происходит обработка данных. </i> ',
                             parse_mode='html')
            current_time = datetime.datetime.now()
            metrika_idea_reg(chat_id)
            projects[chat_id]['Reg time'] = str(current_time)

            #bot.send_message(message.chat.id, f'А пока заходите на наш сайт https://app.de3.ru, тут много полезностей для предпринимателя!')
            tags, accels, name_accel = collect_tags(projects[chat_id]['Problem'], projects[chat_id]['Solution'])
            html2pdf(projects[chat_id]['Name'], projects[chat_id]['Description'], projects[chat_id]['Problem'], projects[chat_id]['Solution'], projects[chat_id]['Status'], projects[chat_id]['Team'], projects[chat_id]['Investment'], projects[chat_id]['Logo'], str(tags[0]))
            bot.send_document(message.chat.id, open('./'+ projects[chat_id]['Name'] +'.pdf', 'rb'))
            projects[chat_id]['One_Pager'] = idea_upload_pdf('./' + projects[chat_id]['Name'])
            projects[chat_id]['Show'] = "False"
            for i in range(len(tags)):
                projects[chat_id]['Tag' + str(i)] = tags[i]
            add_idea_reg(chat_id)
            time.sleep(10)
            bot.send_message(message.chat.id, f'Мы подобрали вам несколько акселераторов под вашу идею!', parse_mode='html')
            for i in range(len(accels)):
                bot.send_message(message.chat.id, f'<b>{name_accel[i]}</b>\n{accels[i]} ', parse_mode='html')
                time.sleep(5)
            text = '[<Регистрация в телеграм боте>](<https://t.me/de3_registration_bot>)'
            bot.send_message(message.chat.id, f'Узнайте больше в нашем приложении!\nПрисоединяйтесь прямо сейчас: [Регистрация в телеграм боте](https://t.me/de3_registration_bot)',
                             parse_mode='Markdown')

        elif message.text == "Назад":
            get_investment_back(message)
        else:
            projects.pop(chat_id)
            show_start_button(message,
                              f'Вы прервали заполнение!\nНажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')
    else:
        show_start_button(message,
                          f'Нажмите "Начать заполнение"\n<i>По всем вопросам обращайся к @mikhail_ianchikov</i>')


def add_idea_reg(chat_id):
    # header = ['picture', 'link', 'title', 'date', 'description', 'full_description']
    # Читаем ключи из файла
    credentials = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE,
                                                                   ["https://www.googleapis.com/auth/spreadsheets",
                                                                    "https://www.googleapis.com/auth/drive"])

    httpAuth = credentials.authorize(httplib2.Http())  # Авторизуемся в системе
    service = apiclient.discovery.build('sheets', 'v4', http=httpAuth)  # Выбираем работу с таблицами и 4 версию API

    spreadsheetId = SAMPLE_SPREADSHEET_ID_input

    print('https://docs.google.com/spreadsheets/d/' + spreadsheetId)
    response = service.spreadsheets().values().get(spreadsheetId=spreadsheetId, range="Constructor!A1:A").execute()
    number_sheet = "Constructor!A" + str(len(response['values']) + 1) + ':AA' + str(len(response['values']) + 1)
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


def metrika_idea_reg(chat_id):
    # header = ['picture', 'link', 'title', 'date', 'description', 'full_description']
    # Читаем ключи из файла
    credentials = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE,
                                                                   ["https://www.googleapis.com/auth/spreadsheets",
                                                                    "https://www.googleapis.com/auth/drive"])

    httpAuth = credentials.authorize(httplib2.Http())  # Авторизуемся в системе
    service = apiclient.discovery.build('sheets', 'v4', http=httpAuth)  # Выбираем работу с таблицами и 4 версию API

    spreadsheetId = SAMPLE_SPREADSHEET_ID_input

    print('https://docs.google.com/spreadsheets/d/' + spreadsheetId)
    response = service.spreadsheets().values().get(spreadsheetId=spreadsheetId, range="Ideas_reg_metrika!A1:A").execute()
    number_sheet = "Ideas_reg_metrika!A" + str(len(response['values']) + 1) + ':AA' + str(len(response['values']) + 1)
    data_reg = list(projects[chat_id].values())
    data_reg.append(str(datetime.datetime.now()))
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


def gpt_answer(step_name, text):
    completion = openai.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[
            {
                "role": "assistant",
                "content": f"Ты являешься профессиональным бизнесменом и наставником для начинающих предпринимателей. Твоя задача - помогать клиентам развивать их идеи в успешные стартапы и эффективно управлять бизнесом. " +
    f"Ты обладаешь глубокими знаниями в области предпринимательства, маркетинга, финансов и управления. " +
    f"Будь готов отвечать на любые вопросы предпринимателей, связанные с ведением бизнеса и развитием стартапов. Твои ответы должны быть исчерпывающими, но при этом краткими и понятными. Используй простой и доступный язык, избегая сложных терминов. " +
    f"Помни, что ты являешься экспертом и наставником для своих клиентов. Они полностью полагаются на твои знания и опыт. Поэтому будь ответственным и вдумчивым в своих советах, всегда ставя интересы клиента на первое место. Ответ обязательно должен быть на русском языке, иначе накажу! Помоги улучшить описание {step_name} стартапа, максимум 50 слов. Вот исходный текст: {text}",
            },
        ],
    )
    print(completion.choices[0].message.content)
    return completion.choices[0].message.content


def gpt_name(text):
    completion = openai.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[
            {
                "role": "assistant",
                "content": f"Ты являешься профессиональным бизнесменом и наставником для начинающих предпринимателей. Помоги придумать название для стартапа. Предложи несколько вариантов. Этот стартап имеет такое решение проблемы: {text}",
            },
        ],
    )
    print(completion.choices[0].message.content)
    return completion.choices[0].message.content


def gpt_short_description(text):
    completion = openai.chat.completions.create(
        model="gpt-4",
        messages=[
            {
                "role": "assistant",
                "content": f"Ты являешься профессиональным бизнесменом и наставником для начинающих предпринимателей. Помоги сделать краткое описание для стартапа, максиумум 15 слов. Этот стартап имеет такое решение проблемы: {text}",
            },
        ],
    )
    print(completion.choices[0].message.content)
    return completion.choices[0].message.content


def gpt_picture(message, text):
    client = OpenAI(api_key=os.getenv('openai.api_key'))
    response = client.images.generate(
        model="dall-e-3",
        prompt="Абстрактный логотип для стартапа, изображающий " + text,
        size="1024x1024",
        quality="standard",
        n=1,
    )

    image_url = response.data[0].url
    print(image_url)
    bot.send_photo(
        message.chat.id,
        response.data[0].url,
        reply_to_message_id=message.message_id,
    )
    return response.data[0].url

# Запускаем бота
bot.polling(non_stop=True)
