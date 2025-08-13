import os
from random import sample, shuffle
from telebot import TeleBot, types
from dotenv import load_dotenv
from support_func import get_image_and_name, get_articles, get_image_for_article

load_dotenv()
TELEGRAM_TOKEN = os.getenv('TELEGRAM_TOKEN')
bot = TeleBot(token=TELEGRAM_TOKEN)
MAX_MISTAKES = 15
user_state = {}

articles = get_articles()
COUNT_ART = len(articles)
art_set = set(articles)

@bot.message_handler(commands=['start'])
def start(message):
    chat_id = message.chat.id
    if chat_id in user_state:
        del user_state[chat_id]

    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    test1_btn = types.KeyboardButton(text='Тест артикулов')
    test2_btn = types.KeyboardButton(text='Тест товаров')
    complet_test_btn = types.KeyboardButton(text='Завершить тестирование')
    keyboard.add(test1_btn, test2_btn, complet_test_btn)
    bot.send_message(
        message.chat.id,
        "Привет! Этот бот содержит два теста на проверку знания артикулов и на знание товаров.\n"
        "Выберете тестирование.",
        reply_markup=keyboard
    )

@bot.message_handler(func=lambda message: message.text in ['Тест артикулов', 'Тест товаров'])
def test(message):
    chat_id = message.chat.id
    
    if chat_id in user_state:
        bot.send_message(chat_id, "Завершите текущий тест перед началом нового.")
        return

    remaining_art = articles.copy()
    shuffle(remaining_art)
    user_state[chat_id] = {
        'remaining_art': remaining_art,
        'wrong_answers': [],
        'current_question': None,
        'control': 0,
        'question_num': 0
    }

    if message.text == 'Тест артикулов':
        user_state[chat_id]['test_type'] = 'articles'
        bot.send_message(
            message.chat.id,
            "В этом тесте тебе будут показывать 4 артикула и одно фототовара, один из артикулов праильный.\n"
            "Нужно нажать на соответсвующий артикул."
        )
    else:
        user_state[chat_id]['test_type'] = 'prods'
        bot.send_message(
        message.chat.id,
            "В этом тесте тебе будут показывать 4 товара и один артикул, один из товаров праильный.\n"
            "Нужно нажать на соответсвующий номер товара."
        )
    ask_next_question(chat_id, user_state[chat_id]['test_type'])

def ask_next_question(chat_id, test_type):
    user_data = user_state[chat_id]
    user_data['question_num'] += 1

    if not user_data:
        bot.send_message(chat_id, "Пожалуйста начните тест заново")
        return

    if not user_data['remaining_art']:
        finish_test(chat_id)
        return

    correct_art = user_data['remaining_art'].pop(0)
    correct_image, name = get_image_and_name(correct_art)
    wrong_articles = sample(list(art_set - {correct_art}), 3)

    if(test_type) == 'articles':
        options = [correct_art] + wrong_articles
        shuffle(options)
        user_data['current_question'] = {
            'correct': correct_art,
            'options': options,
            'product_name': name
        }
        keyboard = types.InlineKeyboardMarkup(row_width=2)
        buttons = [types.InlineKeyboardButton(opt, callback_data=opt) for opt in options]
        keyboard.add(*buttons)

        bot.send_photo(
            chat_id,
            photo=correct_image,
            caption=f"Вопрос номер #{user_data['question_num']}\nКакой артикул у этого товара?",
            reply_markup=keyboard
        )
    else:
        wrong_images = [get_image_for_article(art) for art in wrong_articles]
        all_images = [correct_image] + wrong_images
        shuffle(all_images)
        correct_index = all_images.index(correct_image) + 1
        user_data['current_question'] = {
            'product_name': name,
            'options': all_images,
            'correct': str(correct_index)
        }

        media_group = [
            types.InputMediaPhoto(all_images[0], caption='1'),
            types.InputMediaPhoto(all_images[1], caption='2'),
            types.InputMediaPhoto(all_images[2], caption='3'),
            types.InputMediaPhoto(all_images[3], caption='4'),
        ]
        bot.send_media_group(chat_id, media_group)
        keyboard = types.InlineKeyboardMarkup(row_width=4)
        buttons = [types.InlineKeyboardButton(str(opt), callback_data=str(opt)) for opt in range(1,5)]
        keyboard.add(*buttons)
        
        bot.send_message(
            chat_id,
            f"Вопрос номер #{user_data['question_num']}\nКакое фото соответствует артикулу {correct_art}",
            reply_markup=keyboard
        )

@bot.callback_query_handler(func=lambda call: True)
def handle_answer(call):
    try:
        chat_id = call.message.chat.id
        user_data = user_state.get(chat_id)
        question = user_data.get('current_question')

        if not user_data or not question:
            bot.answer_callback_query(chat_id, "Сессия устарела. Начните тест заново.")
            return

        if not user_data or not question or user_data.get('control') == MAX_MISTAKES:
            bot.answer_callback_query(call.id)
            bot.send_message(chat_id, "Превышен лимит ошибок!\nНачните тест заново.")
            del user_state[chat_id]
            return

        selected = call.data
        correct = question['correct']

        if selected != correct:
            user_data['control'] += 1
            user_data['wrong_answers'].append({
                'product_name': question['product_name'],
                'selected': selected,
                'correct': correct,
            })
            bot.answer_callback_query(call.id)
            bot.send_message(chat_id, "❌ Неверно!")
        else:
            bot.answer_callback_query(call.id)
            bot.send_message(chat_id, "✅ Верно!")

        ask_next_question(chat_id, user_data['test_type'])
    except Exception as e:
        print(f"Error in handle_answer: {e}")
        bot.answer_callback_query(call.id, "Произошла ошибка. Попробуйте снова.")

def finish_test(chat_id):
    user_data = user_state.get(chat_id)
    wrong_answers = user_data['wrong_answers']

    if not wrong_answers:
        bot.send_message(chat_id, "🎉 Поздравляю! Вы ответили правильно на все вопросы!")
    else:
        errors_text = "\n\n".join([
            f"Товар: {item['product_name']}\n"
            f"Вы выбрали: {item['selected']}\n"
            f"Правильный ответ: {item['correct']}"
            for item in wrong_answers
        ])
        bot.send_message(
            chat_id,
            f"Тест завершен!\n"
            f"Вы ошиблись в {user_data['control']} из {COUNT_ART}:\n\n"
            f"{errors_text}\n\n"
            "Можете пройти тест еще раз."
        )

    if chat_id in user_state:
        del user_state[chat_id]
    get_image_and_name.cache_clear()
    get_image_for_article.cache_clear()

@bot.message_handler(func=lambda message: message.text == 'Завершить тестирование')
def completion(message):
    chat_id = message.chat.id
    if chat_id in user_state:
        del user_state[chat_id]
    else:
        bot.send_message(
        chat_id,
        "Тест уже завершен."
        )
        return
    bot.send_message(
        chat_id,
        "Тест завершен. Можно начинать новый!"
    )

if __name__ == '__main__':
    print("Бот запущен")
    try:
        bot.polling(none_stop=True, interval=2, timeout=30, long_polling_timeout=10)
    except Exception as e:
        print("Бот остановлен из за ошибки: {e}")