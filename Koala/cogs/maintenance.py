# File: cogs/maintenance.py

import discord
from discord.ext import commands
import json
import os

CONFIG_FILE = "config.json"


def load_config():
    """Load config safely."""
    if not os.path.exists(CONFIG_FILE):
        return {"MAINTENANCE_MODE": False}
    with open(CONFIG_FILE, "r") as file:
        return json.load(file)


def save_config(config):
    """Save config safely."""
    with open(CONFIG_FILE, "w") as file:
        json.dump(config, file, indent=4)


def set_maintenance_status(status: bool):
    """Update maintenance mode status in config.json."""
    config = load_config()
    config["MAINTENANCE_MODE"] = status
    save_config(config)


class Maintenance(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.group(invoke_without_command=True)
    @commands.is_owner()
    async def maintenance(self, ctx):
        """Base maintenance command - shows current status."""
        config = load_config()
        status = "ON 🔧" if config.get("MAINTENANCE_MODE") else "OFF ✅"
        await ctx.send(f"Maintenance mode is currently **{status}**")

    @maintenance.command()
    @commands.is_owner()
    async def on(self, ctx):
        """Enable maintenance mode."""
        set_maintenance_status(True)
        await ctx.send("🔧 Maintenance mode has been **enabled**!")

    @maintenance.command()
    @commands.is_owner()
    async def off(self, ctx):
        """Disable maintenance mode."""
        set_maintenance_status(False)
        await ctx.send("✅ Maintenance mode has been **disabled**!")


async def setup(bot):
    await bot.add_cog(Maintenance(bot))
