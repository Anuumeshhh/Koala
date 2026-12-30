import discord
from discord.ext import commands
import json
import os

class Stats(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.stats_file = "cogs/json/stats.json"
        self.stats2_file = "cogs/json/stats2.json"
        self.stats = self.load_stats(self.stats_file)
        self.ensure_fields()

    def load_stats(self, path):
        try:
            with open(path, "r") as file:
                return json.load(file)
        except FileNotFoundError:
            return {}

    def save_stats(self):
        with open(self.stats_file, "w") as file:
            json.dump(self.stats, file, indent=4)

    def ensure_fields(self):
        for server_id, players in self.stats.items():
            for player_id, stats_data in players.items():
                if "fouls_earned" not in stats_data:
                    stats_data["fouls_earned"] = 0
                if "saves" not in stats_data:
                    stats_data["saves"] = 0
        self.save_stats()

    @commands.command(name="playercount")
    async def player_count(self, ctx, server_id: str):
        if server_id in self.stats:
            count = len(self.stats[server_id])
            await ctx.send(f"Server `{server_id}` has `{count}` players with data.")
        else:
            await ctx.send(f"Server `{server_id}` has no recorded players.")

    @commands.command(name="serverlist")
    async def server_list(self, ctx):
        server_ids = list(self.stats.keys())
        if server_ids:
            await ctx.send(f"Servers with data: `{', '.join(server_ids)}`")
        else:
            await ctx.send("No servers have recorded player data.")

    @commands.command(name="ensureallfields")
    @commands.has_permissions(administrator=True)
    async def ensure_all_fields(self, ctx):
        self.ensure_fields()
        await ctx.send("✅ All player records updated to ensure missing fields exist.")

    @commands.command(name="addstatsbulk")
    async def add_stats_bulk(
        self,
        ctx,
        server_id: str,
        fouls_earned: int = 0,
        saves: int = 0
    ):
        if server_id not in self.stats:
            await ctx.send(f"Server `{server_id}` not found.")
            return

        for player_id, stats_data in self.stats[server_id].items():
            stats_data["fouls_earned"] += fouls_earned
            stats_data["saves"] += saves

        self.save_stats()
        await ctx.send(
            f"✅ Added to server `{server_id}`:\n"
            f"• Fouls Earned: `{fouls_earned}`\n"
            f"• Saves: `{saves}`"
        )

    @commands.command(name="showservers")
    async def show_servers(self, ctx):
        """Displays all server IDs from stats.json and stats2.json"""
        stats1_ids = set(self.load_stats(self.stats_file).keys())
        stats2_ids = set(self.load_stats(self.stats2_file).keys())

        msg = "**📊 Servers with data:**\n"

        if stats1_ids:
            msg += f"\n**STATS 1 (`stats.json`)**:\n`{', '.join(stats1_ids)}`"
        else:
            msg += "\n**STATS 1**: *(No data found)*"

        if stats2_ids:
            msg += f"\n\n**STATS 2 (`stats2.json`)**:\n`{', '.join(stats2_ids)}`"
        else:
            msg += "\n\n**STATS 2**: *(No data found)*"

        await ctx.send(msg)

# Setup function to add the Cog
async def setup(bot):
    await bot.add_cog(Stats(bot))
