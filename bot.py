import discord
from discord import app_commands
from discord.ext import commands
import aiohttp
import asyncio
from datetime import datetime, timedelta
import pytz
import os
from dotenv import load_dotenv

# ---------------- CONFIG ----------------
load_dotenv()  # legge il file .env

TRELLO_KEY = os.getenv("TRELLO_KEY")
TRELLO_TOKEN = os.getenv("TRELLO_TOKEN")
TRELLO_BANLIST_ID = os.getenv("TRELLO_BANLIST_ID")
ID_CANALE_MODERAZIONE = int(os.getenv("ID_CANALE_MODERAZIONE"))
TOKEN_DISCORD = os.getenv("TOKEN")  # <-- qui prendi il token dal .env

# ---------------- BOT ----------------
intents = discord.Intents.default()
intents.guilds = True
intents.members = True
bot = commands.Bot(command_prefix="/", intents=intents)

# ---------------- UTILITY ----------------
def has_any_role(*role_names):
    async def predicate(interaction: discord.Interaction):
        if any(role.name in role_names for role in interaction.user.roles):
            return True
        await interaction.followup.send('Non hai i ruoli richiesti per eseguire questo comando.', ephemeral=True)
        return False
    return app_commands.check(predicate)

profile_picture_cache = {}

async def get_card_info(name):
    url = f'https://api.trello.com/1/lists/{TRELLO_BANLIST_ID}/cards'
    query = {'key': TRELLO_KEY, 'token': TRELLO_TOKEN}
    async with aiohttp.ClientSession() as session:
        async with session.get(url, params=query) as response:
            if response.status == 200:
                cards = await response.json()
                for card in cards:
                    if card['name'] == name:
                        return card
    return None

async def is_user_banned(name):
    return await get_card_info(name) is not None

async def remove_ban(name):
    card_info = await get_card_info(name)
    if card_info:
        delete_url = f'https://api.trello.com/1/cards/{card_info["id"]}'
        delete_query = {'key': TRELLO_KEY, 'token': TRELLO_TOKEN}
        async with aiohttp.ClientSession() as session:
            async with session.delete(delete_url, params=delete_query) as delete_response:
                return delete_response.status == 200
    return False

async def get_roblox_profile_picture(username):
    if username in profile_picture_cache:
        return profile_picture_cache[username]
    try:
        async with aiohttp.ClientSession() as session:
            url = f'https://users.roblox.com/v1/users/search?keyword={username}'
            async with session.get(url) as response:
                if response.status != 200: return None
                data = await response.json()
                if not data['data']: return None
                user_id = data['data'][0]['id']
                proxy_url = f'https://thumbnails.roblox.com/v1/users/avatar-headshot?userIds={user_id}&size=150x150&format=Png'
                async with session.get(proxy_url) as proxy_response:
                    if proxy_response.status != 200: return None
                    proxy_data = await proxy_response.json()
                    if proxy_data['data'] and 'imageUrl' in proxy_data['data'][0]:
                        image_url = proxy_data['data'][0]['imageUrl']
                        profile_picture_cache[username] = image_url
                        return image_url
    except:
        return None
    return None

def convert_time_to_seconds(time_str):
    unit = time_str[-1]
    amount = int(time_str[:-1])
    if unit == 's': return amount
    if unit == 'm': return amount*60
    if unit == 'h': return amount*3600
    if unit == 'd': return amount*86400
    raise ValueError("Formato tempo non valido")

# ---------------- EVENTI ----------------
@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f'✅ Bot online come {bot.user}')

# ---------------- LOGIN ----------------
bot.run(TOKEN_DISCORD)
