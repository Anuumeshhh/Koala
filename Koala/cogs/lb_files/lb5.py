import discord
from discord.ext import commands
import json
from pathlib import Path
from discord.ui import View, Select
from discord import SelectOption, Embed, Color
import random
from cogs.stats_files.stats import StatsCog


# File Paths
STATS_FILE = Path("cogs/json/stats5.json")
EMBED_IMAGES_FILE = Path("cogs/json/embed_images5.json")



class lb5cog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        

    # Utility Functions
    def load_json(self, path):
        try:
            with open(path, "r") as file:
                return json.load(file)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def save_json(self, path, data):
        with open(path, "w") as file:
            json.dump(data, file, indent=4)

    # Access the calculate_fantasy_points method from StatsCog
    def calculate_fantasy_points(self, stats: dict) -> float:
        stats_cog = self.bot.get_cog("StatsCog")
        if stats_cog:
            return stats_cog.calculate_fantasy_points(stats)
        raise AttributeError("StatsCog is not loaded. Ensure StatsCog is loaded and accessible.")

# ------------------------------------------------LEADERBOARD COMMAND-----------------------------------------

    @commands.command(name="leaderboard5", aliases=["lb5"])
    async def leaderboard(self, ctx, stat_type: str = "matches", limit: int = 15):
        """
        Display the leaderboard for a specified stat type with a custom limit.
        Example: `++lb goals 20` -> Shows top 20 users for goals
        """
        self.server_stats = self.load_json(STATS_FILE)
        guild_id = str(ctx.guild.id)

        valid_stat_types = [
            "matches", "goals", "assists", "shots_taken",
            "successful_dribbled", "passes", "possession_won", "possession_lost", "fouls", "fouls_earned", "saves"
        ]

        if guild_id not in self.server_stats:
            await ctx.send("❌ No stats available for this server.")
            return

        leaderboard_data = self.get_leaderboard_data(guild_id, stat_type, limit)
        embed = self.create_leaderboard_embed(leaderboard_data, stat_type, guild_id, limit)

        view = LeaderboardDropdownView(self, initial_stat=stat_type, user_id=ctx.author.id)
        await ctx.send(embed=embed, view=view)
        await ctx.send("For Leaderboard Image, type `lbimage | lbi` command.")

    
    def get_leaderboard_data(self, guild_id, stat_type, limit):
        """
        Retrieve and sort leaderboard data for the specified stat type and server.
        """
        leaderboard = []
        for user_id, stats in self.server_stats[guild_id].items():
            if stat_type == "fantasy_points":
                # Calculate fantasy points dynamically
                value = self.calculate_fantasy_points(stats)
            else:
                # Use the specified stat type
                value = stats.get(stat_type, 0)
            leaderboard.append((user_id, value))
    
        # Sort leaderboard by value (descending) and return the top `limit`
        leaderboard.sort(key=lambda x: x[1], reverse=True)
        return leaderboard[:limit]


    def create_leaderboard_embed(self, leaderboard_data, stat_type, guild_id, limit):
        """
        Create a formatted leaderboard embed for the selected stat.
        """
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

        embed = Embed(
            title=f"🏆 {stat_title} Leaderboard (Top {limit})",
            color=embed_color,
        )

        leaderboard_lines = [
            f"{'No.':<4}│ {'Name':<23}│  {stat_emoji:<2}",
            f"{'─' * 4}┼{'─' * 24}┼{'─' * 5}"
        ]

        for rank, (user_id, value) in enumerate(leaderboard_data, start=1):
            user = self.bot.get_user(int(user_id))
            username = user.name if user else f"{user_id}"
            leaderboard_lines.append(f"{rank:<4}│ {username:<23}│ {value:>3}")

        embed.description = f"```python\n{chr(10).join(leaderboard_lines)}\n```"

        
        embed.set_footer(text="Select a stat from the dropdown to view another leaderboard.")
        return embed



# Dropdown View for Leaderboard
class LeaderboardDropdownView(View):
    def __init__(self, cog, initial_stat, user_id):
        super().__init__()
        self.cog = cog
        self.stat_type = initial_stat
        self.user_id = user_id
        self.add_item(LeaderboardDropdown(self.cog, self.stat_type, self.user_id))


class LeaderboardDropdown(Select):
    def __init__(self, cog, initial_stat, user_id):
        self.cog = cog
        self.stat_type = initial_stat
        self.user_id = user_id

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

        leaderboard_data = self.cog.get_leaderboard_data(guild_id, selected_stat, 15)
        embed = self.cog.create_leaderboard_embed(leaderboard_data, selected_stat, guild_id, 15)
        view = LeaderboardDropdownView(self.cog, selected_stat, self.user_id)
        await interaction.response.edit_message(embed=embed, view=view)

# -----------------------------------------------------------------------------------------------------------------------


async def setup(bot):
    await bot.add_cog(lb5cog(bot))
