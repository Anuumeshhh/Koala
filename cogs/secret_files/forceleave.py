import discord
from discord.ext import commands

class AdminCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="forceleave", help="Force the bot to leave a server using its server ID.")
    @commands.is_owner()  # Ensure only the bot owner can use this command
    async def forceleave(self, ctx, guild_id: int):
        """
        Command to force the bot to leave a specific server.
        """
        guild = discord.utils.get(self.bot.guilds, id=guild_id)
        if not guild:
            await ctx.send(f"❌ The bot is not in a server with ID `{guild_id}`.")
            return

        try:
            await guild.leave()
            await ctx.send(f"✅ Successfully left the server: `{guild.name}` ({guild_id}).")
        except Exception as e:
            await ctx.send(f"❌ Failed to leave the server `{guild_id}`. Error: {e}")

async def setup(bot):
    await bot.add_cog(AdminCog(bot))
