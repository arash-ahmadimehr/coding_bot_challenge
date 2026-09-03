import telebot
from requests_forwarder import setup_proxy
from telebot.types import ReplyKeyboardMarkup, InlineKeyboardButton, InlineKeyboardMarkup
from database import *
from config import *
import time
setup_proxy(proxy_token=proxy_token)

bot = telebot.TeleBot(Bot_token)
categorys = get_categories()


keyboard1 = ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
keyboard1.add("ورود", "ثبت نام")

main_menu_keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
main_menu_keyboard.add("سوالات", "دستاوردها و آمار کاربر")

category_keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
for category in categorys:
    category_keyboard.add(category)
category_keyboard.add("بازگشت به منوی اصلی")    

user_state = {}

user_selected_category = {}
user_available_tests = {}
user_quiz_sessions = {}

warned_users = {}
last_message_times = {}

max_messages = 15   
time_interval = 10   

def is_spam(chat_id):
    current_time = time.time()
    
    if chat_id not in last_message_times:
        last_message_times[chat_id] = []
        
    last_message_times[chat_id] = [
        t for t in last_message_times[chat_id] 
        if current_time - t <= time_interval
    ]
    
    if len(last_message_times[chat_id]) >= max_messages:
        return True 
    warned_users.pop(chat_id, None)
    
    last_message_times[chat_id].append(current_time)
    return False
@bot.message_handler(commands=['start'])
def welcome(message):
    if is_spam(message.chat.id):
        warned_users[chat_id] = True
        return
    bot.reply_to(message, "hi welcome to the coding challenge bot", reply_markup=keyboard1)


@bot.message_handler(commands=['support'])
def support(message):
    chat_id = message.chat.id
    bot.send_message(chat_id, 'please contact [Support](tg://user?id=5666228500) or send your message here:', parse_mode="MarkdownV2")
    user_state[chat_id] = 'support'
@bot.message_handler(func=lambda m: user_state.get(m.chat.id) == 'support')
def handle_support_messages_step(message):
    chat_id = message.chat.id
    bot.forward_message(CHANNEL_ID, chat_id, message.message_id)
    user_state.pop(chat_id)

@bot.message_handler(func=lambda message: True)
def check_button(message):
    chat_id = message.chat.id
    telegram_id = message.from_user.id
    text = message.text

    if is_spam(chat_id):
        if not warned_users.get(chat_id):
            warned_users[chat_id] = True
        return

    state = user_state.get(telegram_id)

   
    if state == "quiz":
        bot.reply_to(message,"ابتدا آزمون را به پایان برسانید.")
        return

    if text == "ورود":
        if check_user_exists(telegram_id):
            user_state[telegram_id] = "main_menu"
            bot.reply_to(
                message,
                "خوش آمدید!",
                reply_markup=main_menu_keyboard
            )
        else:
            bot.reply_to(
                message,
                "شما هنوز ثبت‌نام نکرده‌اید! لطفاً ابتدا گزینه «ثبت نام» را انتخاب کنید.",
                reply_markup=keyboard1
            )

    

    elif text == "ثبت نام":
        if check_user_exists(telegram_id):
            user_state[telegram_id] = "main_menu"
            bot.reply_to(
                message,
                "این حساب کاربری قبلا ثبت نام کرده است",
                reply_markup=main_menu_keyboard
            )
        else:
            sent_message = bot.reply_to(
                message,
                "لطفا نام خود را وارد کنید:"
            )
            bot.register_next_step_handler(
                sent_message,
                process_registration_step
            )

    

    elif text == "دستاوردها و آمار کاربر":

        if state != "main_menu":
            bot.reply_to(message, "ابتدا وارد منوی اصلی شوید.")
            return

        if not check_user_exists(telegram_id):
            bot.reply_to(
                message,
                "شما هنوز ثبت‌نام نکرده‌اید!",
                reply_markup=keyboard1
            )
            return

        stats = get_user_stats(telegram_id)
        earned_achievements = check_achievements(telegram_id)
        xp = stats["total_score"] * 5
        achievement_xp = 0
        for achievement in earned_achievements:
            achievement_xp += achievement["xp_bonus"]
        total_xp = xp+achievement_xp
        level = (total_xp // 100)+1
        stats_message = (
            "**آمار و عملکرد شما**\n\n"
            f"**تعداد آزمون‌های شرکت کرده:** {stats['total_quizzes']}\n"
            f"**تعداد کل سوالات:** {stats['total_questions']}\n"
            f" **پاسخ‌های صحیح:** {stats['total_score']}\n"
            f" **درصد موفقیت:** {stats['accuracy']}%\n"
            f"level: {level}"
            "\n🏆 **دستاوردهای شما:**\n"
        )
        if earned_achievements:
            for achievement in earned_achievements:
                stats_message += f"🏅 {achievement['name']}\n"
        else:
            stats_message += "هنوز دستاوردی کسب نکرده‌اید.\n"
        bot.reply_to(
            message,
            stats_message,
            parse_mode="Markdown",
            reply_markup=main_menu_keyboard
        )

    

    elif text == "سوالات":

        if state != "main_menu":
            bot.reply_to(message, "این گزینه در حال حاضر در دسترس نیست.")
            return

        user_state[telegram_id] = "category_menu"

        bot.reply_to(
            message,
            "مبحث مورد نظر را انتخاب کنید",
            reply_markup=category_keyboard
        )

    

    elif text == "بازگشت به منوی اصلی":

        user_state[telegram_id] = "main_menu"

        bot.reply_to(
            message,
            "منوی اصلی",
            reply_markup=main_menu_keyboard
        )

    
    elif text in categorys:

        if state != "category_menu":
            bot.reply_to(message, "ابتدا وارد بخش سوالات شوید.")
            return

        tests = get_tests_by_category(text)

        if not tests:
            bot.reply_to(
                message,
                f"هیچ آزمونی برای {text} یافت نشد."
            )
        else:

            tests_keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
            tests_map = {}

            for t in tests:
                tests_keyboard.add(t["title"])
                tests_map[t["title"]] = t["id"]

            tests_keyboard.add("بازگشت به منوی اصلی")

            user_selected_category[telegram_id] = text
            user_available_tests[telegram_id] = tests_map

            user_state[telegram_id] = "test_menu"

            bot.reply_to(
                message,
                f"آزمون‌های {text}:",
                reply_markup=tests_keyboard
            )

    elif (
        state == "test_menu"
        and telegram_id in user_available_tests
        and text in user_available_tests[telegram_id]
    ):

        test_id = user_available_tests[telegram_id][text]
        questions = get_questions_by_test_id(test_id)

        if not questions:
            bot.reply_to(
                message,
                "سوالی برای این آزمون یافت نشد."
            )
        else:

            user_state[telegram_id] = "quiz"

            user_quiz_sessions[telegram_id] = {
                "questions": questions,
                "index": 0,
                "user_answers": {}
            }

            send_question(chat_id, telegram_id)

    else:
        bot.reply_to(message, f"your message is {message.text}")

def send_question(chat_id, user_id, message_id=None):
    session = user_quiz_sessions.get(user_id)
    if not session:
        return

    questions = session["questions"]
    index = session["index"]
    q = questions[index]

    text = f"سوال {index + 1} از {len(questions)}:\n\n{q['question_text']}"
    if q.get('code_snippet'):
        text = text + f"\n\n{q['code_snippet']}"

    keyboard = InlineKeyboardMarkup()


    btn_a = InlineKeyboardButton(f"A) {q['option_a']}", callback_data="ans_A")
    btn_b = InlineKeyboardButton(f"B) {q['option_b']}", callback_data="ans_B")
    btn_c = InlineKeyboardButton(f"C) {q['option_c']}", callback_data="ans_C")
    btn_d = InlineKeyboardButton(f"D) {q['option_d']}", callback_data="ans_D")
    
    keyboard.row(btn_a, btn_b)
    keyboard.row(btn_c, btn_d)

  
    nav_buttons = []
    if index > 0:
        nav_buttons.append(InlineKeyboardButton("قبلی", callback_data="nav_prev"))
    if index < len(questions) - 1:
        nav_buttons.append(InlineKeyboardButton("بعدی", callback_data="nav_next"))
    
    for button in nav_buttons:
        keyboard.add(button)

    keyboard.row(InlineKeyboardButton("پایان آزمون", callback_data="nav_finish"))

    if message_id:
        try:
            bot.edit_message_text(text, chat_id, message_id, reply_markup=keyboard)
        except Exception:
            bot.send_message(chat_id, text, reply_markup=keyboard)
    else:
        bot.send_message(chat_id, text, reply_markup=keyboard)

@bot.callback_query_handler(func=lambda call: True)
def handle_quiz_actions(call):
    chat_id = call.message.chat.id
    telegram_id = call.from_user.id
    if is_spam(chat_id):
        bot.answer_callback_query(call.id," لطفاً چند لحظه صبر کنید!",)
        warned_users[chat_id] = True
        return
    user_id = call.from_user.id
    session = user_quiz_sessions.get(user_id)

    if not session:
        bot.answer_callback_query(call.id, "جلسه یافت نشد.")
        return

    action = call.data


    if action.startswith("ans_"):
        choice = action.split("_")[1]
        session["user_answers"][session["index"]] = choice
        bot.answer_callback_query(call.id, f"گزینه {choice} ثبت شد")

    elif action == "nav_next":
        if session["index"] < len(session["questions"]) - 1:
            session["index"] = session["index"] + 1
            send_question(call.message.chat.id, user_id, message_id=call.message.message_id)
        bot.answer_callback_query(call.id)

    elif action == "nav_prev":
        if session["index"] > 0:
            session["index"] = session["index"] - 1
            send_question(call.message.chat.id, user_id, message_id=call.message.message_id)
        bot.answer_callback_query(call.id)

    elif action == "nav_finish":
        questions = session["questions"]
        user_answers = session["user_answers"]
        score = 0


        for i, q in enumerate(questions):
            user_ans = user_answers.get(i)
            correct_ans = str(q['correct_option']).strip().upper()
            if user_ans == correct_ans:
                score = score + 1

        test_id = questions[0]["test_id"] if questions else 1
        save_user_result(
            telegram_id=user_id,
            test_id=test_id,
            score=score,
            total_questions=len(questions)
        )
        user_state[telegram_id] = "main_menu"
        bot.send_message(
            call.message.chat.id, 
            f"آزمون به پایان رسید.\n\nنتیجه: {score} از {len(questions)} درست", 
            reply_markup=main_menu_keyboard
        )
        

        del user_quiz_sessions[user_id]
        user_available_tests.pop(user_id, None)
        user_selected_category.pop(user_id, None)
        bot.answer_callback_query(call.id)

def process_login_step(message):

    telegram_id = message.from_user.id
    input_username = message.text
    if verify_user(telegram_id, input_username) == True:
        bot.reply_to(message, f"خوش آمدید {input_username}", reply_markup=main_menu_keyboard)
        user_state[telegram_id] = "main_menu"
    else:
        sent_message = bot.reply_to(message, "نام کاربری وارد شده صحیح نیست")
        bot.register_next_step_handler(sent_message, process_login_step)

def process_registration_step(message):
    
    telegram_id = message.from_user.id
    user_name = message.text.strip()

    success = insert_user(telegram_id, user_name)
    
    if success:
        bot.reply_to(
            message, 
            f"ثبت نام شما با نام '{user_name}' با موفقیت انجام شد!", 
            reply_markup=main_menu_keyboard    
        )
        user_state[telegram_id] = "main_menu"
    else:
        sent_message = bot.reply_to(message, "این نام کاربری قبلا انتخاب شده نام دیگری وارد کنید")
        bot.register_next_step_handler(sent_message, process_registration_step)


bot.infinity_polling(skip_pending=True)