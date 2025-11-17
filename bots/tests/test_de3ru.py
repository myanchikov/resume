from playwright.sync_api import Page, expect, TimeoutError
import requests
import telebot
import openai
import time
import os
from dotenv import load_dotenv

#  Тестирование доступности сайта de3.ru, приложения app.de3.ru и доступности Open.ai, а если все хорошо отправляет мотивирующую фразу
load_dotenv()
openai.api_key = os.getenv('openai.api_key')
token = os.getenv('token') # <<< Ваш токен
ac = 'Ваш Телеграм id'

bot = telebot.TeleBot(token)
notification_text = ""


def notification_telegram(notification_text):
    url = f"https://api.telegram.org/bot{token}/sendMessage?chat_id={ac}&text={notification_text}"
    print(requests.get(url).json())
    print(notification_text)

def test_de3_ru(page: Page):
    try:
        page.goto('https://de3.ru/')
        #expect(page.locator('#sbs-697730979-1608193214952')).to_be_visible()
    except:  # noqa: E722
        print("Сайт de3 не отвечает")
        error_text = "Сайт de3 не отвечает"
        notification_telegram(error_text)
    try:
        page.locator('#sbs-697730979-1608193214952').click()
    except:
        print("Кнопка не нажалась")
        error_text = "Кнопка на сайте de3 не найдена"
        notification_telegram(error_text)
    # else:
    #     notification_telegram(notification_text)

def test_app_de3_ru(page: Page):
    # notification_text = notification_text + "Всё хорошо, приложение app.de3.ru работает/n"
    try:
        page.goto('https://app.de3.ru/')
    except:  # noqa: E722
        print("Приложение app.de3.ru не отвечает")
        error_text = "Приложение app.de3.ru не отвечает"
        notification_telegram(error_text)
    try:
        page.get_by_test_id("wf-input").click()
        page.get_by_test_id("wf-input").fill("capitan-@mail.ru")
        page.get_by_label("Согласен(-на)с политикой конфиденциальности, -> Телеграм бот").check()
        page.get_by_label("Continue").click()
        time.sleep(2)
        expect(page.locator("[data-test=\"app-sign-in-title\"]")).to_be_visible()

    except:
        print("Авторизация в приложение app.de3.ru сломалась")
        error_text = "Авторизация в приложение app.de3.ru сломалась"
        notification_telegram(error_text)

def test_gpt_summary_acs():
    try:
        completion = openai.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {
                    "role": "assistant",
                    "content": "Представь, что ты мудрец. В одном предложении напиши мотивирующую фразу дня",
                },
            ],
        )
        decoded_response = completion.choices[0].message.content
        #return completion.choices[0].message.content
        notification_telegram(decoded_response)
        
    except openai.APIError as e:
        print(f"APIError: {e}")
        # Попробовать повторить запрос через некоторое время
        error_text = "APIError Open.AI сломалось"
        notification_telegram(error_text)
    except Exception as e:
        print(f"Unexpected error: {e}")
        error_text = "Неизвестная ошибка Open.AI"
        notification_telegram(error_text)

