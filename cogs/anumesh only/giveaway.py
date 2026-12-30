import asyncio
import random
import discord
from discord.ext import commands
from discord import app_commands
from typing import Optional 
# Only Me and Deep

AUTHORIZED_ID = 778857075409158184
class Koalagiveaway(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
    async def _is_authorized(self, user: discord.abc.User) -> bool:
        if user.id == AUTHORIZED_ID:
            return True
        try:
            return await self.bot.is_owner(user)
        except Exception:
            return False
    @app_commands.command(name="giveaway", description="Start a giveaway")
    @app_commands.describe(
        duration="Duration of the giveaway in minutes",
        winners="Number of winners",
        prize="Prize for the giveaway",
        channel="Channel to host the giveaway in (optional)"
    )
    async def giveaway(
        self,
        interaction: discord.Interaction,
        duration: int,
        winners: int,
        prize: str,
        channel: Optional[discord.TextChannel] = None
    ):
        if not await self._is_authorized(interaction.user):
            await interaction.response.send_message("❌ You are not authorized to start a giveaway.", ephemeral=True)
            return
        target_channel = channel or interaction.channel
        embed = discord.Embed(
            title="🎉 Giveaway!",
            description=f"**Prize:** {prize}\nReact with 🎉 to enter!\n\nHosted by: {interaction.user.mention}",
            color=discord.Color.gold()
        )
        embed.set_footer(text=f"Ends in {duration} minute(s) • {winners} winner(s)")
        giveaway_message = await target_channel.send(embed=embed)
        await giveaway_message.add_reaction("🎉")
        await interaction.response.send_message(f"✅ Giveaway started in {target_channel.mention}!", ephemeral=True)
        # duration waiting 
        await asyncio.sleep(duration * 60)
        try:
            new_message = await target_channel.fetch_message(giveaway_message.id)
        except discord.NotFound:
            return
        reaction = discord.utils.get(new_message.reactions, emoji="🎉")
        if not reaction:
            await target_channel.send("No one entered the giveaway.")
            return
        users = await reaction.users().flatten()
        users = [u for u in users if not u.bot]
        if not users:
            await target_channel.send("No valid users entered the giveaway.")
            return
        if len(users) < winners:
            winners = len(users)
        selected = random.sample(users, winners)
        mentions = ", ".join(u.mention for u in selected)
        await target_channel.send(f"🎉 Congratulations {mentions}! You won **{prize}**!")
    # cog ko register karega jab slash load hoga hope so
    @commands.Cog.listener()
    async def on_ready(self):
        self.bot.tree.add_command(self.giveaway)
        print("Giveaway slash command synced.")
async def setup(bot: commands.Bot):
    await bot.add_cog(Koalagiveaway(bot))