import discord
from discord.ext import commands
import json
from pathlib import Path

# File Paths
STATS_ADS_FILE = Path("cogs/json/statsad.json")
LB_ADS_FILE = Path("cogs/json/lbads.json")
STATS_ACCESS_FILE = Path("cogs/json/stats_access.json")
LB_ACCESS_FILE = Path("cogs/json/lb_access.json")


class AdCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.stats_ads = self.load_json(STATS_ADS_FILE)
        self.lb_ads = self.load_json(LB_ADS_FILE)
        self.stats_access = self.load_json(STATS_ACCESS_FILE)
        self.lb_access = self.load_json(LB_ACCESS_FILE)

    # Utility Functions
    def load_json(self, file_path: Path):
        if file_path.exists():
            try:
                with file_path.open("r", encoding="utf-8") as file:
                    return json.load(file)
            except json.JSONDecodeError as e:
                print(f"Error loading {file_path}: {e}")
        return {}

    def save_json(self, file_path: Path, data: dict):
        file_path.parent.mkdir(parents=True, exist_ok=True)
        with file_path.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=4)

    # Commands
    @commands.command(name="setadstats")
    @commands.has_permissions(administrator=True)
    async def setadstats(self, ctx, *, ad_input: str):
        """
        Set a stats-specific advertisement for the server.
        Input: Title, Description, Link
        Example: Stats Ad, View our stats now, https://link.com
        """
        guild_id = str(ctx.guild.id)
        if guild_id not in self.stats_access:
            await ctx.send("❌ Your server does not have stats advertisement access.")
            return
        
        if not ad_input:
            await ctx.send("❌ Incorrect format! Use: `Title, Description, Link`")
            return

        parts = ad_input.split(",", maxsplit=2)
        if len(parts) != 3:
            await ctx.send("❌ Incorrect format! Use: `Title, Description, Link`")
            return

        title, description, link = [part.strip() for part in parts]
        self.stats_ads[guild_id] = {"title": title, "description": description, "link": link}
        self.save_json(STATS_ADS_FILE, self.stats_ads)

        await ctx.send(f"✅ Stats advertisement set successfully for **{title}**.")

    @commands.command(name="setadlb")
    @commands.has_permissions(administrator=True)
    async def setadlb(self, ctx, *, ad_input: str = None):
        """
        Set a leaderboard-specific advertisement for the server.
        Input: Title, Description, Link
        Example: Leaderboard Ad, Check the leaderboard, https://link.com
        """
        guild_id = str(ctx.guild.id)

        if ad_input is None:
            await ctx.send(
                "ℹ️ To set a leaderboard advertisement, use the following format:\n"
                "`++setadlb Title, Description, Link`\n"
                "Example:\n"
                "`++setadlb Leaderboard Ad, Check the leaderboard, https://link.com`"
            )
            return

        if guild_id not in self.lb_access:
            await ctx.send("❌ Your server does not have leaderboard advertisement access.")
            return

        parts = ad_input.split(",", maxsplit=2)
        if len(parts) != 3:
            await ctx.send("❌ Incorrect format! Use: `Title, Description, Link`")
            return

        title, description, link = [part.strip() for part in parts]
        self.lb_ads[guild_id] = {"title": title, "description": description, "link": link}
        self.save_json(LB_ADS_FILE, self.lb_ads)

        await ctx.send(f"✅ Leaderboard advertisement set successfully for **{title}**.")

    @commands.command(name="showad")
    async def showad(self, ctx):
        """
        Show the current advertisements for the server.
        """
        guild_id = str(ctx.guild.id)
        stats_ad = self.stats_ads.get(guild_id)
        lb_ad = self.lb_ads.get(guild_id)

        if not stats_ad and not lb_ad:
            await ctx.send("❌ No advertisements set for this server.")
            return

        if stats_ad:
            embed = discord.Embed(
                title=stats_ad["title"],
                description=stats_ad["description"],
                color=discord.Color.green(),
            )
            embed.add_field(name="🔗 Link", value=stats_ad["link"], inline=False)
            embed.add_field(name="📋 Ad Type", value="Stats Advertisement", inline=False)
            await ctx.send(embed=embed)

        if lb_ad:
            embed = discord.Embed(
                title=lb_ad["title"],
                description=lb_ad["description"],
                color=discord.Color.blue(),
            )
            embed.add_field(name="🔗 Link", value=lb_ad["link"], inline=False)
            embed.add_field(name="📋 Ad Type", value="Leaderboard Advertisement", inline=False)
            await ctx.send(embed=embed)

    @commands.command(name="adaccess_stats")
    @commands.is_owner()
    async def adaccess_stats(self, ctx, guild_id: str):
        """
        Grant advertisement stats access to a specific server.
        """
        if guild_id in self.stats_access:
            await ctx.send("✅ This server already has stats advertisement access.")
        else:
            self.stats_access[guild_id] = True
            self.save_json(STATS_ACCESS_FILE, self.stats_access)
            await ctx.send(f"✅ Stats access granted to server ID: `{guild_id}`.")

    @commands.command(name="adaccess_lb")
    @commands.is_owner()
    async def adaccess_lb(self, ctx, guild_id: str):
        """
        Grant leaderboard advertisement access to a specific server.
        """
        if guild_id in self.lb_access:
            await ctx.send("✅ This server already has leaderboard advertisement access.")
        else:
            self.lb_access[guild_id] = True
            self.save_json(LB_ACCESS_FILE, self.lb_access)
            await ctx.send(f"✅ Leaderboard access granted to server ID: `{guild_id}`.")

    @commands.command(name="adaccess_stats_list")
    @commands.is_owner()
    async def adaccess_stats_list(self, ctx):
        """
        Show a list of servers with stats advertisement access.
        """
        total = len(self.stats_access)
        servers = "\n".join(self.stats_access.keys()) if total > 0 else "None"

        embed = discord.Embed(title="📊 Stats Ad Access", color=discord.Color.green())
        embed.add_field(name="Total Servers", value=total, inline=False)
        embed.add_field(name="Servers with Access", value=servers, inline=False)
        await ctx.send(embed=embed)

    @commands.command(name="adaccess_lb_list")
    @commands.is_owner()
    async def adaccess_lb_list(self, ctx):
        """
        Show a list of servers with leaderboard advertisement access.
        """
        total = len(self.lb_access)
        servers = "\n".join(self.lb_access.keys()) if total > 0 else "None"

        embed = discord.Embed(title="🏆 Leaderboard Ad Access", color=discord.Color.blue())
        embed.add_field(name="Total Servers", value=total, inline=False)
        embed.add_field(name="Servers with Access", value=servers, inline=False)
        await ctx.send(embed=embed)

    @commands.command(name="invite")
    async def support_command(self, ctx):
        """
        Display the support server and bot invite link.
        """
        embed = discord.Embed(
            title="Support & Invite",
            description=(
                "**Need Help or Want to Invite the Bot?**\n\n"
                "**Support Server:** [Join Here](https://discord.gg/UKJRtAKpAj)\n"
                "**Invite the Bot:** [Click Here](https://discord.com/oauth2/authorize?client_id=1228695992204005518&permissions=8&integration_type=0&scope=bot)"
            ),
            color=discord.Color.blurple(),
        )
        embed.set_footer(text="Contact deepdss for assistance.")
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(AdCog(bot))
