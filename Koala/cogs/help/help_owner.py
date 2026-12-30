from discord.ext import commands
import discord

class OwnerHelp(commands.Cog):
    """Help command for the bot owner only."""

    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="help_owner")
    @commands.is_owner()
    async def help_owner(self, ctx):
        """
        Help command for bot owner only.
        Usage: ++help_owner
        """
        embed = discord.Embed(
            title="Owner Commands",
            description=(
                "**Owner-only commands:**\n\n"
                "`adaccess_stats`, `adaccess_lb`, `adaccess_stats_list`, `adaccess_lb_list`\n"
                "`reload`,`load`,`unload`,\n"
                "`forceleave<serverid>`, `botservers/bs`, `myservers/servers`, `serverinfo`\n"
                "`serverlist`\n"
                "`access <serverid>/ac`, `removeaccess/ra`, `listaccess/la`\n"

            ),
            color=discord.Color.dark_red()
        )
        embed.set_footer(text="These commands are only accessible to the bot owner.")
        await ctx.send(embed=embed)


async def setup(bot):
    await bot.add_cog(OwnerHelp(bot))
