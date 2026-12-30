import discord
from discord.ext import commands
import json
from pathlib import Path
from discord.ui import View, Select
from discord import SelectOption, Embed, Color
from cogs.stats_files.stats import StatsCog


# File Paths
STATS_FILES = {
    "stats1": Path("cogs/json/stats.json"),
    "stats2": Path("cogs/json/stats2.json"),
    "stats3": Path("cogs/json/stats3.json"),
    "stats4": Path("cogs/json/stats4.json"),
    "stats5": Path("cogs/json/stats5.json"),
}

class lb_combinecog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def load_all_stats(self):
        combined = {}
        for key, path in STATS_FILES.items():
            try:
                with open(path, "r") as file:
                    data = json.load(file)
                    for guild_id, users in data.items():
                        if guild_id not in combined:
                            combined[guild_id] = {}
                        for user_id, stats in users.items():
                            if user_id not in combined[guild_id]:
                                combined[guild_id][user_id] = stats.copy()
                            else:
                                for k, v in stats.items():
                                    combined[guild_id][user_id][k] = combined[guild_id][user_id].get(k, 0) + v
            except:
                continue
        return combined

    # Access the calculate_fantasy_points method from StatsCog
    def calculate_fantasy_points(self, stats: dict) -> float:
        stats_cog = self.bot.get_cog("StatsCog")
        if stats_cog:
            return stats_cog.calculate_fantasy_points(stats)
        raise AttributeError("StatsCog is not loaded. Ensure StatsCog is loaded and accessible.")

    def get_leaderboard_data(self, server_stats, guild_id, stat_type, limit):
        leaderboard = []
        for user_id, stats in server_stats.get(guild_id, {}).items():
            if stat_type == "fantasy_points":
                value = self.calculate_fantasy_points(stats)
            else:
                value = stats.get(stat_type, 0)
            leaderboard.append((user_id, value))
        leaderboard.sort(key=lambda x: x[1], reverse=True)
        return leaderboard[:limit]

    def create_leaderboard_embed(self, leaderboard_data, stat_type, guild_id, limit):
        color_mapping = {
            "matches": (Color.gold(), "🏟️"),
            "goals": (Color.blue(), "⚽"),
            "assists": (Color.green(), "🅰️"),
            "shots_taken": (Color.purple(), "🎯"),
            "successful_dribbled": (Color.orange(), "🔥"),
            "passes": (Color.teal(), "🔗"),
            "possession_won": (Color.dark_green(), "🛡️"),
            "possession_lost": (Color.dark_red(), "⚠️"),
            "fantasy_points": (Color.gold(), "✨"),
            "fouls": (Color.red(), "🚫"),
            "fouls_earned": (Color.yellow(), "🏅"),
            "saves": (Color.blue(), "🛡️")
        }

        embed_color, stat_emoji = color_mapping.get(stat_type, (Color.default(), "📊"))
        stat_title = stat_type.replace("_", " ").title()

        embed = Embed(title=f"🏆 {stat_title} Leaderboard (Top {limit})", color=embed_color)
        leaderboard_lines = [
            f"{'No.':<4}│ {'Name':<23}│  {stat_emoji:<2}",
            f"{'─' * 4}┼{'─' * 24}┼{'─' * 5}"
        ]

        for rank, (user_id, value) in enumerate(leaderboard_data, start=1):
            user = self.bot.get_user(int(user_id))
            username = user.name if user else f"{user_id}"
            leaderboard_lines.append(f"{rank:<4}│ {username:<23}│ {value:>3}")

        embed.description = f"```python\n{chr(10).join(leaderboard_lines)}\n```"
        embed.set_footer(text=f"Top {limit} players • {stat_type.replace('_', ' ').title()}")
        return embed

    @commands.command(name="lb_combine", aliases=["lbc"])
    async def lb_combine(self, ctx, limit: int = 20):
        """
        Combined leaderboard from stats1 to stats5.
        """
        server_stats = self.load_all_stats()
        guild_id = str(ctx.guild.id)

        if guild_id not in server_stats:
            await ctx.send("❌ No stats available for this server.")
            return

        initial_stat = "matches"
        leaderboard_data = self.get_leaderboard_data(server_stats, guild_id, initial_stat, limit)
        embed = self.create_leaderboard_embed(leaderboard_data, initial_stat, guild_id, limit)

        # ✅ This line was missing proper arguments
        view = LeaderboardDropdownView(self, initial_stat, ctx.author.id, server_stats, limit)
        await ctx.send(embed=embed, view=view)


        

# Dropdown View for Leaderboard
class LeaderboardDropdownView(View):
    def __init__(self, cog, initial_stat, user_id,server_stats,limit):
        super().__init__()
        self.add_item(LeaderboardDropdown(cog,initial_stat, user_id, server_stats,limit))


class LeaderboardDropdown(Select):
    def __init__(self, cog, initial_stat, user_id, server_stats, limit):
        self.cog = cog
        self.stat_type = initial_stat
        self.user_id = user_id
        self.server_stats = server_stats
        self.limit = limit

        options = [
            SelectOption(label="Matches", value="matches", emoji="🏟️"),
            SelectOption(label="Goals", value="goals", emoji="⚽"),
            SelectOption(label="Assists", value="assists", emoji="🅰️"),
            SelectOption(label="Shots Taken", value="shots_taken", emoji="🎯"),
            SelectOption(label="Successful Dribbled", value="successful_dribbled", emoji="🔥"),
            SelectOption(label="Passes", value="passes", emoji="🔗"),
            SelectOption(label="Possession Won", value="possession_won", emoji="🛡️"),
            SelectOption(label="Possession Lost", value="possession_lost", emoji="⚠️"),
            SelectOption(label="Fantasy points", value="fantasy_points", emoji="✨"),
            SelectOption(label="Fouls", value="fouls", emoji="🚫"),
            SelectOption(label="Fouls Earned", value="fouls_earned", emoji="🏅"),
            SelectOption(label="Saves", value="saves", emoji="🛡️")]
        super().__init__(placeholder="Select a stat to view the leaderboard...", min_values=1, max_values=1, options=options)

    async def callback(self, interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ You cannot interact with this dropdown.", ephemeral=True)
            return

        selected_stat = self.values[0]
        guild_id = str(interaction.guild.id)

        leaderboard_data = self.cog.get_leaderboard_data(self.server_stats, guild_id, selected_stat, self.limit)
        embed = self.cog.create_leaderboard_embed(leaderboard_data, selected_stat, guild_id, self.limit)
        view = LeaderboardDropdownView(self.cog, selected_stat, self.user_id, self.server_stats, self.limit)

        await interaction.response.edit_message(embed=embed, view=view)



async def setup(bot):
    await bot.add_cog(lb_combinecog(bot))
