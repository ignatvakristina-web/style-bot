import logging
import asyncio
import os
from aiogram import Bot, Dispatcher
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv
from openai import OpenAI

# Загружаем переменные окружения из .env
load_dotenv()
BOT_TOKEN = os.getenv('BOT_TOKEN')
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')

logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# Инициализируем OpenAI клиент
client = OpenAI(api_key=OPENAI_API_KEY)

# Состояния для диалога
class Form(StatesGroup):
    shape = State()
    hair = State()
    eyes = State()
    skin = State()
    colors = State()
    situation = State()
    accessories = State()
    photo_choice = State()
    photo_upload = State()

def keyboard(options):
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=opt, callback_data=opt)] for opt in options]
    )

@dp.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await message.answer("Привет! Я бот-стилист 👗\nНапиши /style, чтобы я помогла с подбором образа!")

@dp.message(Command("style"))
async def style(message: Message, state: FSMContext):
    await message.answer("1. Твой тип фигуры:", reply_markup=keyboard([
        "песочные часы", "треугольник", "груша", "яблоко", "прямоугольник"]))
    await state.set_state(Form.shape)

@dp.callback_query(Form.shape)
async def shape_handler(callback: CallbackQuery, state: FSMContext):
    await state.update_data(shape=callback.data)
    await callback.message.edit_text("2. Цвет волос:", reply_markup=keyboard([
        "темный", "светлый", "рыжий", "каштановый"]))
    await state.set_state(Form.hair)

@dp.callback_query(Form.hair)
async def hair_handler(callback: CallbackQuery, state: FSMContext):
    await state.update_data(hair=callback.data)
    await callback.message.edit_text("3. Цвет глаз:", reply_markup=keyboard([
        "голубые", "синие", "темные", "карие", "зеленые"]))
    await state.set_state(Form.eyes)

@dp.callback_query(Form.eyes)
async def eyes_handler(callback: CallbackQuery, state: FSMContext):
    await state.update_data(eyes=callback.data)
    await callback.message.edit_text("4. Цвет кожи:", reply_markup=keyboard([
        "светлый", "средний", "смуглый", "темный"]))
    await state.set_state(Form.skin)

@dp.callback_query(Form.skin)
async def skin_handler(callback: CallbackQuery, state: FSMContext):
    await state.update_data(skin=callback.data)
    await callback.message.edit_text("5. Предпочтения в цветах:", reply_markup=keyboard([
        "яркие", "пастельные", "черный", "белый", "люблю смешивать"]))
    await state.set_state(Form.colors)

@dp.callback_query(Form.colors)
async def color_handler(callback: CallbackQuery, state: FSMContext):
    await state.update_data(colors=callback.data)
    await callback.message.edit_text("6. Для какой ситуации подбираем образ:", reply_markup=keyboard([
        "на свидание", "на работу", "на учебу", "на море", "повседневный"]))
    await state.set_state(Form.situation)

@dp.callback_query(Form.situation)
async def situation_handler(callback: CallbackQuery, state: FSMContext):
    await state.update_data(situation=callback.data)
    await callback.message.edit_text("7. Нужны ли аксессуары:", reply_markup=keyboard([
        "да", "нет"]))
    await state.set_state(Form.accessories)

@dp.callback_query(Form.accessories)
async def accessories_handler(callback: CallbackQuery, state: FSMContext):
    await state.update_data(accessories=callback.data)
    await callback.message.edit_text("Хочешь загрузить фото для более точного анализа?", reply_markup=keyboard(["Да", "Нет"]))
    await state.set_state(Form.photo_choice)

@dp.callback_query(Form.photo_choice)
async def photo_choice(callback: CallbackQuery, state: FSMContext):
    if callback.data.lower() == "да":
        await callback.message.edit_text("Пришли, пожалуйста, свое фото")
        await state.set_state(Form.photo_upload)
    else:
        await finish_style(callback.message, state)

@dp.message(Form.photo_upload)
async def handle_photo(message: Message, state: FSMContext):
    await message.answer("Фото получено! Анализ пока недоступен. Продолжаю...")
    await finish_style(message, state)

async def finish_style(message: Message, state: FSMContext):
    data = await state.get_data()

    prompt = f"""
Ты профессиональный стилист. Сгенерируй подробный стильный образ для пользователя на основе следующих данных:
- Тип фигуры: {data.get("shape")}
- Цвет волос: {data.get("hair")}
- Цвет глаз: {data.get("eyes")}
- Цвет кожи: {data.get("skin")}
- Цветовые предпочтения: {data.get("colors")}
- Ситуация: {data.get("situation")}
- Аксессуары: {data.get("accessories")}
Образ должен включать в себя верх, низ (или платье), обувь, аксессуары (если выбраны), макияж и причёску. Формат — дружелюбный текст с рекомендациями, не нумерованный.
"""

    try:
        response = client.chat.completions.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": "Ты модный стилист-консультант."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.9,
        )
        result = response.choices[0].message.content
    except Exception as e:
        logging.error(f"OpenAI API error: {e}")
        result = "Произошла ошибка при генерации образа. Попробуй позже."

    await message.answer("✨ Вот твой стильный образ:\n\n" + result)
    await state.clear()

if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))
