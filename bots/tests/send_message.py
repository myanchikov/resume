from playwright.sync_api import Page, expect, TimeoutError
import requests
import telebot

import os
from dotenv import load_dotenv

# Отправка сообщения пользователю в Телеграм
load_dotenv()
token = os.getenv('token') # <<< Ваш токен
ac = 'Telegram id пользователя'

bot = telebot.TeleBot(token)

def send_message_users(notification_text):
    url = f"https://api.telegram.org/bot{token}/sendMessage?chat_id={ac}&text={notification_text}"
    print(requests.get(url).json())
    print(notification_text)

error_text = "Здравствуйте, Елена! Была небольшая проблема с активацией вашего премиум-аккаунта. В регистрации был указан mail@yandex.ru, а при акивации Mail@yandex.ru. Исправили данную неточность при вводе почты в разных регистрах. Спасибо, что вы с нами! По всем вопросам можете обращаться к @mikhail_ianchikov. Команда DE3."
send_message_users(error_text)


