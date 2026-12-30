import discord
from discord.ext import commands, tasks
import os
import asyncio
import aiohttp
import io
import json
from pathlib import Path
import math
from datetime import datetime, timedelta
from discord.ui import Modal, TextInput
from discord import Interaction, ButtonStyle
import pytz
import traceback


CONFIG_FILE = "config.json"

def get_maintenance_status():
    """Always load the latest maintenance mode status from config.json."""
    with open(CONFIG_FILE, "r") as file:
        config = json.load(file)
    return config["MAINTENANCE_MODE"]



with open("token.txt") as file:
    token=file.read()

STATS_FILE = Path("cogs/stats.json")  # Define STATS_FILE globally at the top
SCHEDULE_FILE = ("cogs/schedules.json") 
PREFIX_FILE = Path("cogs/prefixes.json")

def load_prefixes():
    """Load prefixes from a JSON file."""
    try:
        with open(PREFIX_FILE, "r") as file:
            return json.load(file)
    except FileNotFoundError:
        return {}
def get_prefix(bot, message):
    """
    Return the prefix for the server or a default value.
    """
    prefixes = load_prefixes()
    return prefixes.get(str(message.guild.id), "+")  # Default prefix is "!"


bot = commands.Bot(command_prefix = get_prefix,help_command=None,  intents=discord.Intents.all())

 
@bot.event
async def on_ready():
    print(f"{bot.user.name} is online!")
    # Sync slash commands to the Discord server
    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} slash commands!")
    except Exception as e:
        print(f"Failed to sync commands: {e}")
# Load Cogs Automatically
async def load():
    """
    Recursively load all python files under ./cogs as extensions.
    Skips any __init__.py files (they are package markers, not cogs).
    """
    cogs_root = Path("cogs").resolve()
    project_root = cogs_root.parent.resolve()

    if not cogs_root.exists():
        print(f"[autoloader] cogs folder not found: {cogs_root}")
        return

    py_files = sorted(cogs_root.rglob("*.py"))
    loaded = 0
    failed = []

    for file in py_files:
        if file.name == "__init__.py":
            continue  # important: skip __init__.py files

        # module path relative to project root, e.g. cogs/stats_files/stats5.py -> cogs.stats_files.stats5
        try:
            rel = file.with_suffix("").resolve().relative_to(project_root)
            module = ".".join(rel.parts)
        except Exception:
            # fallback: relative to cogs folder
            rel = file.with_suffix("").resolve().relative_to(cogs_root)
            module = "cogs." + ".".join(rel.parts)

        try:
            await bot.load_extension(module)
            print(f"✅ Loaded: {module}")
            loaded += 1
        except Exception:
            tb = traceback.format_exc()
            print(f"❌ Failed to load {module}:\n{tb}")
            failed.append((module, tb))

    print(f"[autoloader] Summary — loaded: {loaded}, failed: {len(failed)}")

@bot.check
async def maintenance_check(ctx):
    """Block commands if maintenance mode is enabled."""
    if get_maintenance_status():  # Now it always loads the latest status
        await ctx.send("Maintenance mode is enabled  ")
        return False  # Prevent command execution
    return True  # Allow command execution

@bot.command()
async def clear_commands(ctx):
    """
    Clear all slash commands globally.
    """
    try:
        await bot.tree.clear_commands(guild=None)  # Pass a guild ID here to clear for a specific guild
        await bot.tree.sync()  # Sync to apply the changes
        await ctx.send("All slash commands cleared globally!")
    except Exception as e:
        await ctx.send(f"Error clearing commands: {e}")


# Add the sync command
@bot.command()
async def sync(ctx):
    """Sync the slash commands with Discord."""
    try:
        synced = await bot.tree.sync()
        await ctx.send(f"Synced {len(synced)} commands globally!")
    except Exception as e:
        await ctx.send(f"Error syncing commands: {e}")


            	
@bot.command()
async def addphoto(ctx, channel: discord.TextChannel, *, extra_text=None):
    success = False

    if ctx.message.reference:
        # If the command is a reply to another message
        referenced_message = await ctx.channel.fetch_message(ctx.message.reference.message_id)
        if referenced_message.attachments:
            for attachment in referenced_message.attachments:
                if any(attachment.filename.lower().endswith(ext) for ext in ["jpg", "jpeg", "png", "gif", "bmp"]):
                    image = await attachment.to_file()
                    await channel.send(content=referenced_message.content + "\n" + (extra_text or ""))
                    await channel.send(file=image)
                    success = True
        elif referenced_message.embeds:
            embed = referenced_message.embeds[0]
            if embed.image and embed.image.url:
                image_url = embed.image.url
                await send_image_from_url(ctx, channel, image_url, referenced_message.content + "\n" + (extra_text or ""))
                success = True
            else:
                await ctx.send("The referenced embed does not contain an image.")
        else:
            await ctx.send("The referenced message does not contain an image or embed.")
    elif ctx.message.attachments:
        # Handle attached image
        for attachment in ctx.message.attachments:
            if any(attachment.filename.lower().endswith(ext) for ext in ["jpg", "jpeg", "png", "gif", "bmp"]):
                image = await attachment.to_file()
                await channel.send(content=ctx.message.content + "\n" + (extra_text or ""))
                await channel.send(file=image)
                success = True
    else:
        await ctx.send("Please reply to a message with an image or attach an image.")

    if success:
        await ctx.message.add_reaction("✅")

async def send_image_from_url(ctx, channel, image_url, content):
    async with aiohttp.ClientSession() as session:
        async with session.get(image_url) as response:
            if response.status == 200:
                data = await response.read()
                file = discord.File(fp=io.BytesIO(data), filename="image.jpg")
                await channel.send(content=content)
                await channel.send(file=file)
                await ctx.send(f"Image and text sent to {channel.mention}")
                await ctx.message.add_reaction("✅")
            else:
                await ctx.send("Failed to retrieve the image from the URL.")



async def main():
    async with bot:
        await load()
        await bot.start(token)

asyncio.run(main())
