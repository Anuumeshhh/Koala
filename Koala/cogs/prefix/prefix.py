import discord
from discord.ext import commands
import json
from pathlib import Path

# File to store server-specific prefixes
PREFIX_FILE = Path("cogs/prefix/prefixes.json")


def load_prefixes():
    """Load prefixes from a JSON file."""
    try:
        with open(PREFIX_FILE, "r") as file:
            return json.load(file)
    except FileNotFoundError:
        return {}


def save_prefixes(prefixes):
    """Save prefixes to a JSON file."""
    with open(PREFIX_FILE, "w") as file:
        json.dump(prefixes, file, indent=4)


class PrefixCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.prefixes = load_prefixes()

    @commands.command(name="setprefix", help="Set a custom prefix for the server.")
    @commands.has_permissions(administrator=True)
    async def set_prefix(self, ctx, new_prefix: str):
        """
        Command to set a custom prefix for the server.
        """
        self.prefixes[str(ctx.guild.id)] = new_prefix
        save_prefixes(self.prefixes)
        await ctx.send(f"Prefix updated to `{new_prefix}` for this server.")

    @commands.Cog.listener()
    async def on_message(self, message):
        """
        Check if the bot is mentioned and respond with the current prefix.
        """
        if message.author.bot or not message.guild:
            return

        # Check if the bot is mentioned
        if self.bot.user in message.mentions:
            guild_id = str(message.guild.id)
            prefix = self.prefixes.get(guild_id, "+")
            await message.channel.send(f"My prefix for this server is `{prefix}`. Type {prefix}help to get the info \n Need Stats access or have any queries ? Kindly DM this bot")

    @commands.Cog.listener()
    async def on_guild_remove(self, guild):
        """
        Remove prefix entry if the bot leaves a server.
        """
        guild_id = str(guild.id)
        if guild_id in self.prefixes:
            del self.prefixes[guild_id]
            save_prefixes(self.prefixes)


async def setup(bot):
    await bot.add_cog(PrefixCog(bot))
