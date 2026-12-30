# cogs/koala.py
"""
Koala cog — allows one exclusive user (and bot owner) to make the bot send messages,
and lets you configure a monitored channel that auto-relays messages by authorized users.

Place in: project/cogs/koala.py
Load like your other cogs (discord.py v2.x):
    async with bot:
        await bot.load_extension("cogs.koala")
"""

from typing import Optional, Dict
import json
import os

import discord
from discord.ext import commands

CONFIG_PATH = "data/koala_config.json"
AUTHORIZED_ID = 778857075409158184

def ensure_config():
    folder = os.path.dirname(CONFIG_PATH)
    if folder:
        os.makedirs(folder, exist_ok=True)
    if not os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump({}, f)


def load_config() -> Dict[str, int]:
    ensure_config()
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        return {}


def save_config(cfg: Dict[str, int]) -> None:
    ensure_config()
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)


class Koala(commands.Cog):
    """Cog to allow a single authorized user (and bot owner) to send messages via the bot,
    and to monitor one guild channel for automatic relays."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.config = load_config()  # stored as { "<guild_id>": <channel_id> }

    # ---------- helpers ----------
    async def _is_authorized(self, user: discord.abc.User) -> bool:
        if user.id == AUTHORIZED_ID:
            return True
        try:
            return await self.bot.is_owner(user)
        except Exception:
            return False

    def _get_monitored(self, guild: discord.Guild) -> Optional[int]:
        return self.config.get(str(guild.id))

    def _set_monitored(self, guild: discord.Guild, channel_id: int) -> None:
        self.config[str(guild.id)] = channel_id
        save_config(self.config)

    # ---------- commands ----------
    @commands.command(name="setup")
    @commands.guild_only()
    async def setup(self, ctx: commands.Context, channel: discord.TextChannel):
        """+setup #channel — set the monitored channel for this guild (authorized only)."""
        if not await self._is_authorized(ctx.author):
            return await ctx.reply("You are not authorized to run this command.", mention_author=True)

        self._set_monitored(ctx.guild, channel.id)
        embed = discord.Embed(
            title="Koala Setup Complete",
            description=f"Now monitoring {channel.mention} for authorized relays in **{ctx.guild.name}**.",
            color=discord.Color.green()
        )
        embed.set_footer(text="Authorized user messages in the monitored channel will be relayed by the bot.")
        await ctx.reply(embed=embed, mention_author=False)

    @commands.command(name="setchannel")
    @commands.guild_only()
    async def setchannel(self, ctx: commands.Context, channel: discord.TextChannel):
        """Alias of +setup"""
        await self.setup.callback(self, ctx, channel)  # reuse logic (works same as calling method)

    @commands.command(name="say")
    async def say(self, ctx: commands.Context, target: Optional[discord.TextChannel] = None, *, content: Optional[str] = None):
        """
        +say <optional #channel> <text>
        Examples:
          +say hello
          +say #other-channel hello everyone
        Only AUTHORIZED_ID or bot owner may use this command.
        """
        if not await self._is_authorized(ctx.author):
            return await ctx.reply("You are not authorized to use this command.", mention_author=True)

        # If a channel was provided but no message text
        if target and content is None:
            return await ctx.reply("Please provide the message text after the channel.", mention_author=True)

        # If no target channel provided, use current channel
        if target is None:
            target = ctx.channel
            if content is None:
                return await ctx.reply("Please provide the message to send.", mention_author=True)

        # Forward attachments if any
        files = []
        for att in ctx.message.attachments:
            try:
                files.append(await att.to_file())
            except Exception:
                continue

        # Send message as the bot
        try:
            if files:
                await target.send(content or "", files=files)
            else:
                await target.send(content or "")
        except discord.Forbidden:
            return await ctx.reply("Bot lacks permissions to send messages/files in the target channel.", mention_author=True)
        except Exception as e:
            return await ctx.reply(f"Failed to send message: {e}", mention_author=True)

        # Reply with confirmation embed
        embed = discord.Embed(
            title="Sent",
            description=f"Message sent to {target.mention}",
            color=discord.Color.blurple()
        )
        if content:
            snippet = content if len(content) <= 1000 else content[:1000] + "..."
            embed.add_field(name="Content", value=snippet, inline=False)
        if files:
            embed.add_field(name="Attachments", value=f"{len(files)} forwarded.", inline=False)
        await ctx.reply(embed=embed, mention_author=False)

    @commands.command(name="koalastatus")
    @commands.guild_only()
    async def koalastatus(self, ctx: commands.Context):
        """Show configured monitored channel for this guild."""
        monitored = self._get_monitored(ctx.guild)
        if not monitored:
            return await ctx.reply("No monitored channel configured for this server.", mention_author=False)
        channel = ctx.guild.get_channel(monitored)
        if channel:
            return await ctx.reply(f"Currently monitoring: {channel.mention}", mention_author=False)
        await ctx.reply(f"Configured channel ID `{monitored}` not found (maybe deleted).", mention_author=False)

    # ---------- events ----------
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        # ignore bots and DMs
        if message.author.bot or message.guild is None:
            return

        monitored_id = self._get_monitored(message.guild)
        if monitored_id is None:
            return

        if message.channel.id != monitored_id:
            return

        if not await self._is_authorized(message.author):
            return

        content = message.content or ""
        files = []
        for att in message.attachments:
            try:
                files.append(await att.to_file())
            except Exception:
                continue

        # Send as bot
        try:
            if files and content.strip() == "":
                await message.channel.send(files=files)
            elif files:
                await message.channel.send(content, files=files)
            else:
                await message.channel.send(content)
            # Try to delete original to make bot message the visible one
            try:
                await message.delete()
            except discord.Forbidden:
                pass
        except Exception as e:
            await message.channel.send(embed=discord.Embed(title="Relay Failed", description=f"`{e}`", color=discord.Color.red()))
            return

        

async def setup(bot: commands.Bot) -> None:
    """discord.py v2.x async setup entrypoint (same pattern as your help_owner.py)."""
    await bot.add_cog(Koala(bot))
