import os
import json
from typing import Optional, Dict
import discord
from discord.ext import commands
from discord import PartialEmoji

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

class KoalaReact(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.config = load_config()
    async def _is_authorized(self, user: discord.abc.User) -> bool:
        if user.id == AUTHORIZED_ID:
            return True
        try:
            return await self.bot.is_owner(user)
        except Exception:
            return False

    @commands.command(name="addreaction")
    async def addreaction(self, ctx: commands.Context, message_id: int, reaction: str, channel: Optional[discord.TextChannel] = None):
        if not await self._is_authorized(ctx.author):
            return
        target_channel = channel or ctx.channel
        try:
            message = await target_channel.fetch_message(message_id)
        except (discord.NotFound, discord.Forbidden, discord.HTTPException):
            return
        try:
            emoji = PartialEmoji.from_str(reaction) if reaction.startswith(("<:", "<a:")) else reaction
            await message.add_reaction(emoji)
            await ctx.message.add_reaction("✅")
        except discord.HTTPException:
            return

async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(KoalaReact(bot))