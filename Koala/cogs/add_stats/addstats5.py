import discord
from discord.ext import commands
import json
import re
from typing import Union
from pathlib import Path
import aiohttp
import asyncio
from PIL import Image, ImageDraw, ImageFont
import datetime
import io
import os
import hashlib
import random
from discord.ui import Select, View
from discord import SelectOption
from cogs.stats_files.stats import StatsCog

# File Paths
STATS_FILE = Path("cogs/json/stats5.json")


class Addstats5Cog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.server_stats = self.load_json(STATS_FILE)
        
    def load_json(self, file_path: Path):
        """
        Load JSON data from a file. Return an empty dict if the file doesn't exist or fails to load.
        """
        if file_path.exists():
            try:
                with file_path.open("r", encoding="utf-8") as file:
                    return json.load(file)
            except (json.JSONDecodeError, OSError) as e:
                print(f"Error loading {file_path}: {e}")
        return {}

    def save_json(self, file_path: Path, data: dict):
        """
        Save JSON data to a file. Create parent directories if needed.
        """
        try:
            file_path.parent.mkdir(parents=True, exist_ok=True)
            with file_path.open("w", encoding="utf-8") as file:
                json.dump(data, file, indent=4)
        except OSError as e:
            print(f"Error saving {file_path}: {e}")

    def save_stats(self):
        """
        Save server stats to the stats file.
        """
        self.save_json(STATS_FILE, self.server_stats)

        
    
    # Access the calculate_fantasy_points method from StatsCog
    def calculate_fantasy_points(self, stats: dict) -> float:
        stats_cog = self.bot.get_cog("StatsCog")
        if stats_cog:
            return stats_cog.calculate_fantasy_points(stats)
        raise AttributeError("StatsCog is not loaded. Ensure StatsCog is loaded and accessible.")

    def generate_match_report(self, guild_id, main_players, substitution_players):
        """
        Generate a match report with key stats and highlights as an embed.
        """
        # Calculate top performers
        all_players = main_players + substitution_players
        # Top Scorer
        top_scorer = max(all_players, key=lambda x: x["goals"])
        # Most Assists
        most_assists = max(all_players, key=lambda x: x["assists"])
        # Best Defender (least possession lost)
        best_defender = max(all_players, key=lambda x: x["possession_won"])
        # Total Goals and Assists
        total_goals = sum(player["goals"] for player in all_players)
        total_assists = sum(player["assists"] for player in all_players)

        # Create the embed
        embed = discord.Embed(
            title="📝 Match Report",
            description="Here are the key stats and highlights from the match!",
            color=discord.Color.blue(),
        )

        # Add fields for top performers
        embed.add_field(
            name="🏅 Top Scorer",
            value=f"<@{top_scorer['user_id']}> with **{top_scorer['goals']} goals**",
            inline=False,
        )
        embed.add_field(
            name="🎯 Most Assists",
            value=f"<@{most_assists['user_id']}> with **{most_assists['assists']} assists**",
            inline=False,
        )
        embed.add_field(
            name="🛡️ Best Defender",
            value=f"<@{best_defender['user_id']}> with **{best_defender['possession_won']} possession won**",
            inline=False,
        )

        # Add fields for totals
        embed.add_field(
            name="⚽ Total Goals",
            value=f"**{total_goals} goals** scored in the match",
            inline=False,
        )
        embed.add_field(
            name="🅰️ Total Assists",
            value=f"**{total_assists} assists** made in the match",
            inline=False,
        )

        return embed
    
    def parse_player_stats(self, lines):
        """
        Parse raw player stats lines into a list of dictionaries.
        """
        stats_pattern = r"\*?(\d{17,19})\s+(\d+)\.(\d+)\.(\d+)\.(\d+)\.(\d+)\.(\d+)\.(\d+)\.(\d+)"
        players = []

        for line in lines:
            match = re.match(stats_pattern, line.strip())
            if not match:
                continue

            user_id = match.group(1)
            stats = list(map(int, match.groups()[1:]))

            player_data = {
                "user_id": user_id,
                "goals": stats[0],
                "assists": stats[1],
                "shots_taken": stats[2],
                "successful_dribbled": stats[3],
                "passes": stats[4],
                "possession_won": stats[5],
                "possession_lost": stats[6],
                "fouls": stats[7],
                "fouls_earned": stats[8],
                "saves": stats[9],
            }
            players.append(player_data)

        return players



# ----------------------- STATS COMMANDS ---------------------------------------------------
    @commands.command(name="addstats5", aliases=["as5"])
    @commands.has_permissions(administrator=True)
    async def addstats(self, ctx):
        ALLOWED_USER_ID = 244163358205542410
        if not (ctx.author.guild_permissions.administrator or ctx.author.id == ALLOWED_USER_ID):
            await ctx.send("❌ You do not have permission to use this command.")
            return

        self.server_stats = self.load_json(STATS_FILE)
        guild_id = str(ctx.guild.id)

        if not ctx.message.reference:
            await ctx.send("Please reply to a message containing raw statistics.")
            return

        try:
            replied_message = await ctx.channel.fetch_message(ctx.message.reference.message_id)
        except:
            await ctx.send("❌ Failed to fetch the replied message.")
            return

        content = replied_message.content.strip()
        emoji = "<a:loading:1333038783347687514>"
        temp_message = await ctx.send(f"{emoji} Processing stats...")

        code_blocks = re.findall(r"```(?:text\n)?(.*?)```", content, re.DOTALL)
        if not code_blocks:
            await temp_message.edit(content="❌ No valid stats found. Please use the correct format.")
            return

        main_players = []
        substitution_players = []

        if len(code_blocks) > 0:
            try:
                lines = [line.strip() for line in code_blocks[0].split('\n') if line.strip()]
                main_lines = [line for line in lines if re.match(r'^\d+\s+\d+(?:\.\d+){9}$', line)]

                if not main_lines:
                    await temp_message.edit(content="❌ No valid player stats found in the main players section.")
                    return

                main_players = [self._parse_single_player_stats(line) for line in main_lines]
            except Exception as e:
                await temp_message.edit(content=f"❌ Error parsing main players: {str(e)}")
                return

        if len(code_blocks) > 1:
            try:
                lines = [line.strip() for line in code_blocks[1].split('\n') if line.strip()]
                sub_lines = [line[1:].strip() for line in lines 
                            if line.startswith('*') and re.match(r'^\*\d+\s+\d+(?:\.\d+){9}$', line)]

                substitution_players = [self._parse_single_player_stats(line) for line in sub_lines]
            except Exception as e:
                await temp_message.edit(content=f"❌ Error parsing substitution players: {str(e)}")
                return

        if guild_id not in self.server_stats:
            self.server_stats[guild_id] = {}

        stat_keys = [
            "goals", "assists", "shots_taken", "successful_dribbled",
            "passes", "possession_won", "possession_lost", "fouls",
            "fouls_earned", "saves"
        ]

        successful_main = 0
        for player in main_players:
            user_id = player["user_id"]
            if user_id not in self.server_stats[guild_id]:
                self.server_stats[guild_id][user_id] = {"matches": 0, **{k: 0 for k in stat_keys}}

            for key in stat_keys:
                self.server_stats[guild_id][user_id][key] += player[key]
            self.server_stats[guild_id][user_id]["matches"] += 1
            successful_main += 1

        successful_subs = 0
        for player in substitution_players:
            user_id = player["user_id"]
            if user_id not in self.server_stats[guild_id]:
                self.server_stats[guild_id][user_id] = {"matches": 0, **{k: 0 for k in stat_keys}}

            for key in stat_keys:
                self.server_stats[guild_id][user_id][key] += player[key]
            self.server_stats[guild_id][user_id]["matches"] += 1
            successful_subs += 1

        self.save_json(STATS_FILE, self.server_stats)

        await temp_message.delete()
        result_msg = await ctx.send(
            f"✅ Stats added: {successful_main} main players, {successful_subs} substitutions"
        )

        try:    
            match_report = self.generate_match_report(guild_id, main_players, substitution_players)
            await ctx.send(embed=match_report)
        except Exception as e:
            await ctx.send(f"⚠️ Generated match report but couldn't send embed: {str(e)}")

    def _parse_single_player_stats(self, line):
        parts = line.split()
        if len(parts) != 2:
            raise ValueError(f"Invalid stats format. Expected 'USERID 1.2.3.4.5.6.7.8.9.10', got '{line}'")

        user_id = parts[0]
        stats = parts[1].split('.')
        if len(stats) != 10:
            raise ValueError(f"Expected 10 stats, got {len(stats)} in '{parts[1]}'")

        try:
            return {
                "user_id": user_id,
                "goals": int(stats[0]),
                "assists": int(stats[1]),
                "shots_taken": int(stats[2]),
                "successful_dribbled": int(stats[3]),
                "passes": int(stats[4]),
                "possession_won": int(stats[5]),
                "possession_lost": int(stats[6]),
                "fouls": int(stats[7]),
                "fouls_earned": int(stats[8]),
                "saves": int(stats[9]),
            }
        except ValueError:
            raise ValueError(f"All stats must be numbers. Invalid format in '{parts[1]}'")

    
    @commands.command(name="removestats5", aliases=["rs5"])
    @commands.has_permissions(administrator=True)
    async def removestats(self, ctx):
        ALLOWED_USER_ID = 244163358205542410
        if not (ctx.author.guild_permissions.administrator or ctx.author.id == ALLOWED_USER_ID):
            await ctx.send("❌ You do not have permission to use this command.")
            return

        self.server_stats = self.load_json(STATS_FILE)
        guild_id = str(ctx.guild.id)

        if not ctx.message.reference:
            await ctx.send("Please reply to a message containing raw statistics.")
            return

        try:
            replied_message = await ctx.channel.fetch_message(ctx.message.reference.message_id)
        except:
            await ctx.send("❌ Failed to fetch the replied message.")
            return

        content = replied_message.content.strip()
        emoji = "<a:loading:1333038783347687514>"
        temp_message = await ctx.send(f"{emoji} Processing stats removal...")

        code_blocks = re.findall(r"```(?:text\n)?(.*?)```", content, re.DOTALL)
        if not code_blocks:
            await temp_message.edit(content="❌ No valid stats found. Please use the correct format.")
            return

        main_players = []
        substitution_players = []

        if len(code_blocks) > 0:
            try:
                lines = [line.strip() for line in code_blocks[0].split('\n') if line.strip()]
                main_lines = [line for line in lines if re.match(r'^\d+\s+\d+(?:\.\d+){9}$', line)]

                if not main_lines:
                    await temp_message.edit(content="❌ No valid player stats found in the main players section.")
                    return

                main_players = [self._parse_single_player_stats(line) for line in main_lines]
            except Exception as e:
                await temp_message.edit(content=f"❌ Error parsing main players: {str(e)}")
                return

        if len(code_blocks) > 1:
            try:
                lines = [line.strip() for line in code_blocks[1].split('\n') if line.strip()]
                sub_lines = [line[1:].strip() for line in lines 
                            if line.startswith('*') and re.match(r'^\*\d+\s+\d+(?:\.\d+){9}$', line)]

                substitution_players = [self._parse_single_player_stats(line) for line in sub_lines]
            except Exception as e:
                await temp_message.edit(content=f"❌ Error parsing substitution players: {str(e)}")
                return

        if guild_id not in self.server_stats:
            await temp_message.edit(content="❌ No stats found for this server.")
            return

        successful_main_removals = 0
        successful_sub_removals = 0

        stat_keys = [
            "goals", "assists", "shots_taken", "successful_dribbled",
            "passes", "possession_won", "possession_lost", "fouls",
            "fouls_earned", "saves"
        ]

        for player in main_players:
            user_id = player["user_id"]
            if user_id in self.server_stats[guild_id]:
                for key in stat_keys:
                    self.server_stats[guild_id][user_id][key] = max(
                        0, self.server_stats[guild_id][user_id][key] - player[key]
                    )
                self.server_stats[guild_id][user_id]["matches"] = max(
                    0, self.server_stats[guild_id][user_id]["matches"] - 1
                )
                successful_main_removals += 1

        for player in substitution_players:
            user_id = player["user_id"]
            if user_id in self.server_stats[guild_id]:
                for key in stat_keys:
                    self.server_stats[guild_id][user_id][key] = max(
                        0, self.server_stats[guild_id][user_id][key] - player[key]
                    )
                self.server_stats[guild_id][user_id]["matches"] = max(
                    0, self.server_stats[guild_id][user_id]["matches"] - 1
                )
                successful_sub_removals += 1

        self.save_json(STATS_FILE, self.server_stats)

        await temp_message.delete()
        await ctx.send(
            f"✅ Stats removed: {successful_main_removals} main players, {successful_sub_removals} substitutions"
        )

    @commands.command(name="resetstats5")
    async def resetstats(self, ctx):
        ALLOWED_USER_ID = 244163358205542410  # Replace with the specific user ID
        # Check if the user is either an administrator or the specific allowed user
        if not (ctx.author.guild_permissions.administrator or ctx.author.id == ALLOWED_USER_ID):
            await ctx.send("❌ You do not have permission to use this command.")
            return

        """
        Reset all server stats with confirmation. Requires administrator permissions.
        """
        guild_id = str(ctx.guild.id)
        self.server_stats = self.load_json(STATS_FILE)

        if guild_id not in self.server_stats:
            await ctx.send("❌ No stats found for this server.")
            return

        # Send confirmation prompt
        confirmation_message = await ctx.send(
            "⚠️ **Are you sure you want to reset all server stats?**\n"
            "React with ✅ to confirm or ❌ to cancel."
        )
        await confirmation_message.add_reaction("✅")
        await confirmation_message.add_reaction("❌")

        def check(reaction, user):
            return (
                user == ctx.author
                and str(reaction.emoji) in ["✅", "❌"]
                and reaction.message.id == confirmation_message.id
            )

        try:
            reaction, _ = await self.bot.wait_for("reaction_add", check=check, timeout=60.0)
        except TimeoutError:
            await ctx.send("⏰ Confirmation timed out. Reset canceled.")
            return

        if str(reaction.emoji) == "❌":
            await ctx.send("❌ Server stats reset canceled.")
            return

        # Reset stats if confirmed
        del self.server_stats[guild_id]
        self.save_json(STATS_FILE, self.server_stats)
        await ctx.send("✅ Server stats have been successfully reset.")

async def setup(bot):
    await bot.add_cog(Addstats5Cog(bot))
