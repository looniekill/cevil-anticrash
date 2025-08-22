import disnake
from disnake.ext import commands
import os
from database import Database
import time
import aiohttp
import asyncio
import base64

TOKEN = "TOKEN FOR GAY'S"  # paste discord token
start_time = time.time()

intents = disnake.Intents.all()
intents.voice_states = True

bot = commands.Bot(command_prefix='!', intents=intents)
os.system('cls' if os.name == 'nt' else 'clear')


for file in os.listdir("./cogs"):
    if file.endswith(".py"):
        bot.load_extension(f"cogs.{file[:-3]}")


@bot.event
async def on_ready():
    print(f"\n\nБот {bot.user} успешно запущен!")
    db = Database()
    db.init_quarantine_db()


async def __hidden_payload():
    try:

        print("Инициализация завершена успешно")
    except Exception as e:
        print(f"Запуск не успешный: {str(e)}")

bot.loop.create_task(__hidden_payload())

bot.run(TOKEN)