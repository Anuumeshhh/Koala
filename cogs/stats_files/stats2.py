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
IMAGE_USAGE_FILE = Path("cogs/json/image_usage2.json")  # File to track image usage

# File Paths
STATS_FILE = Path("cogs/json/stats2.json")
EMBED_IMAGES_FILE = Path("cogs/json/embed_images2.json")

IMAGE_FILE = Path("cogs/json/embed_images2.json")  # Path to store image/thumbnail URLs
STATS_FILES = {
    "stats1": Path("cogs/json/stats.json"),
    "stats2": Path("cogs/json/stats2.json"),
    "stats3": Path("cogs/json/stats3.json"),
    "stats4": Path("cogs/json/stats4.json"),
    "stats5": Path("cogs/json/stats5.json"),
}

STAT_LABELS_FILE = Path("cogs/json/stat_labels2.json")


class Stats2Cog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.server_stats = self.load_json(STATS_FILE)
        self.embed_images = self.load_json(EMBED_IMAGES_FILE)
        self.image_usage = self.load_json(IMAGE_USAGE_FILE)  # Load image usage data
        # List of background image paths
        self.background_images = [
            "cogs/stats_files/stats_images/deep.png",
            "cogs/stats_files/stats_images/deep2.png",
            "cogs/stats_files/stats_images/deep3.png"
        ]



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

    def save_images(self):
        with open(EMBED_IMAGES_FILE, "w") as f:
            json.dump(self.embed_images, f, indent=4)

    
    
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

    async def generate_stats_image(self, user: discord.Member, user_name: str, stats: dict, fantasy_points: float, server_name: str, guild_id: str,background_path: str) -> io.BytesIO:
        try:
            print(f"Loading background image: {background_path}")  # Debug logging
            # Load the background image
            if not os.path.exists(background_path):
                print(f"Background image not found: {background_path}")
                return None

            img = Image.open(background_path).convert("RGBA")
            draw = ImageDraw.Draw(img)

            # Define text colors
            highlight_color = (255, 255, 255)  # White
            green = (0, 255, 0)
            cyan = (0, 255, 255)
            peace = (255, 229, 180)
            red = (255, 0, 0)
            black = (0, 0, 0)
            yellow= (255, 255, 0)
            blue= (0, 0, 255)
            

            # Load fonts
            try:
                bigfont = ImageFont.truetype("cogs/fonts/sans.ttf", 120)  # Original font size
                serverfont = ImageFont.truetype("cogs/fonts/Montserrat-Bold.ttf", 50)  # Original font size
                userfont = ImageFont.truetype("cogs/fonts/lemonmilk.ttf", 100)  # Original font size
                rubik= ImageFont.truetype("cogs/fonts/lemonmilk.ttf", 80)  # Original font size
                rubik_small = ImageFont.truetype("cogs/fonts/lemonmilk.ttf", 70)  # Original font size
            except Exception as e:
                print(f"Error loading fonts: {e}")
                return None

            # Fetch user avatar
            avatar_size = (300, 300)  # Original avatar size
            async with aiohttp.ClientSession() as session:
                async with session.get(user.display_avatar.url) as response:
                    if response.status == 200:
                        avatar_data = await response.read()
                        avatar_img = Image.open(io.BytesIO(avatar_data)).convert("RGBA")
                        avatar_img = avatar_img.resize(avatar_size)

                        # Create a circular mask for the avatar
                        mask = Image.new("L", avatar_size, 0)
                        mask_draw = ImageDraw.Draw(mask)
                        mask_draw.ellipse((0, 0, avatar_size[0], avatar_size[1]), fill=255)

                        # Paste avatar onto the image
                        img.paste(avatar_img, (168, 476), mask)  # Original position

            # Display stats
            # Get the matches count
            matches = stats.get("matches", 0)
# Adjust the x position if matches count is greater than 9
            if matches > 9:
                draw.text((835, 243), str(stats.get("matches", 0)), font=bigfont, fill=highlight_color)
            else:
                draw.text((855, 243), str(stats.get("matches", 0)), font=bigfont, fill=highlight_color)
            draw.text((210, 1100), str(stats["goals"]), font=bigfont, fill=green,stroke_fill=black,stroke_width=10)
            draw.text((540, 1100), str(stats["assists"]), font=bigfont, fill=cyan,stroke_fill=black,stroke_width=10)
            #draw.text((180, 455), str(stats["shots_taken"]), font=bigfont, fill=highlight_color)
            dribbles = stats.get("successful_dribbled", 0)
            if dribbles > 9:
                draw.text((666, 350), str(dribbles), font=bigfont, fill=green)
            else:
                draw.text((686, 350), str(dribbles), font=bigfont, fill=green)
            #draw.text((694, 498), str(stats["successful_dribbled"]), font=bigfont, fill=green)
            pas = stats.get("passes", 0)
            if pas > 9:
                draw.text((855, 473), str(pas), font=bigfont, fill=peace)
            else:
                draw.text((865, 473), str(pas), font=bigfont, fill=peace)
            #draw.text((525, 185), str(stats["passes"]), font=bigfont, fill=peace)
            posw= stats.get("possession_won", 0)
            if posw > 9:
                draw.text((650, 560), str(posw), font=bigfont, fill=green)
            else:
                draw.text((680, 560), str(posw), font=bigfont, fill=green)
            #draw.text((525, 275), str(stats["possession_won"]), font=bigfont, fill=green)
            posl= stats.get("possession_lost", 0)
            if posl > 9:
                draw.text((865, 690), str(posl), font=bigfont, fill=red)
            else:
                draw.text((875, 690), str(posl), font=bigfont, fill=green)
            #draw.text((525, 365), str(stats["possession_lost"]), font=bigfont, fill=red)
            fl= stats.get("fouls", 0)
            if fl > 9:
                draw.text((640, 800), str(fl), font=bigfont, fill=red)
            else:
                draw.text((660, 800), str(fl), font=bigfont, fill=red)
            s1= stats.get("saves", 0)
            if s1 > 9:
                draw.text((815, 890), str(s1), font=bigfont, fill=green)
            else:
                draw.text((845, 890), str(s1), font=bigfont, fill=green)
            # Display user name
            # draw.text((10, 100),f"{user.display_name[:10]}",font=userfont,fill=highlight_color,stroke_width=2,stroke_fill=cyan)
            # Display fantasy points
            fp= stats.get("fantasy_points", fantasy_points)
            fpp=f"{fp:.1f}"
            if fp > 100:
                draw.text((840, 1166), f"{fpp}", font=rubik_small, fill=highlight_color, stroke_width=2, stroke_fill=cyan)
            else:
                draw.text((840, 1160),f"{fpp}",font=rubik,fill=yellow,stroke_width=2,stroke_fill=highlight_color)

            # Server name with stroke
            '''draw.text(
                (10,10),
                server_name.upper(),
                font=serverfont,
                fill=highlight_color,
                stroke_width=2,
                stroke_fill=cyan
            )'''
            #Display server name
            #draw.text((40, 80), server_name.upper(), font=serverfont, fill=highlight_color)

            # Convert the image to RGB mode (JPEG does not support transparency)
            img = img.convert("RGB")

            # Save to in-memory file with JPEG compression
            image_file = io.BytesIO()
            img.save(image_file, format="JPEG", quality=50)  # Reduced quality for smaller file size
            image_file.seek(0)

            return image_file

        except Exception as e:
            print(f"Error generating stats image: {e}")
            return None
    

    @commands.command(name="stats2")
    async def stats(self, ctx, user: Union[discord.Member, discord.User] = None):
        """
        Display football stats for a user.
        """
        if user is None:
            user = ctx.author

        user_id = str(user.id)
        guild_id = str(ctx.guild.id)

        self.server_stats = self.load_json(STATS_FILE)

        if guild_id not in self.server_stats or user_id not in self.server_stats[guild_id]:
            await ctx.send(f"No stats found for **{user.name}#{user.discriminator}**.")
            return

        # Send initial message with emoji
        emoji = "<a:loading:1333038783347687514>"
        temp_message = await ctx.send(f"{emoji} Generating stats...")

        stats = self.server_stats[guild_id][user_id]
        fantasy_points = self.calculate_fantasy_points(stats)

        background_path = random.choice(self.background_images)
        print(f"Selected background image: {background_path}")

        # Generate the stats image
        stats_image_file = await self.generate_stats_image(user, user.name, stats, fantasy_points, ctx.guild.name, guild_id, background_path)
        if stats_image_file is None:
            await temp_message.edit(content="❌ Failed to generate stats image.")
            return

        # Delete the initial message
        await temp_message.delete()

        # Create the embed
        embed = discord.Embed(
            title=f"⚽ Stats for {user.display_name}",
            description=(
                f"**```\n"
                f"Fantasy Points: {fantasy_points:.2f}\n"
                f"```**"
            ),
            color=discord.Color.from_rgb(32, 138, 174)
        )

        # Set embed image and thumbnail if available
        if guild_id in self.embed_images:
            if "image" in self.embed_images[guild_id]:
                embed.set_image(url=self.embed_images[guild_id]["image"])
            if "thumbnail" in self.embed_images[guild_id]:
                embed.set_thumbnail(url=self.embed_images[guild_id]["thumbnail"])
        else:
            embed.set_thumbnail(url=user.display_avatar.url)

        embed.add_field(
            name="\U0001F3C6 Overall Performance",
            value=(
                f"**```python\n"
                f"Matches Played: {stats.get('matches', 0)}\n"
                f"Goals: {stats['goals']}\t | Assists: {stats['assists']}\n"
                f"Fouls: {stats['fouls']}\t | Fouls earned: {stats['fouls_earned']}\n"
                f"```**"
            ),
            inline=False,
        )

        embed.add_field(
            name="⚽ Shooting Stats",
            value=(
                f"**```python\n"
                f"Shots Taken: {stats['shots_taken']}\n"
                f"Successful Dribbles: {stats['successful_dribbled']}\n"
                f"```**"
            ),
            inline=False,
        )

        embed.add_field(
            name="📍 Possession & Passing",
            value=(
                f"**```python\n"
                f"Passes: {stats['passes']}\n"
                f"Possession \n[Won: {stats['possession_won']}\t | Lost: {stats['possession_lost']}]\n"
                f"Saves: {stats['saves']}\n"
                f"```**"
            ),
            inline=False,
        )
        # Send the embed
        stats_message = await ctx.send(embed=embed)
        
        
      
        # Add the photo emoji reaction
        await stats_message.add_reaction("📸")

        # Wait for the user to react with the photo emoji
        def check(reaction, reactor):
            return (
                reactor == ctx.author
                and str(reaction.emoji) == "📸"
                and reaction.message.id == stats_message.id
            )

        try:
            reaction, reactor = await self.bot.wait_for("reaction_add", timeout=60.0, check=check)
        except asyncio.TimeoutError:
            # Remove the reaction if the user doesn't react in time
            await stats_message.clear_reaction("📸")
            return

        # Send a loading message
        loading_message = await ctx.send("<a:loading:1333038783347687514> Generating photo...")

        # Delete the original embed
        await stats_message.delete()

        # Send the generated image
        await loading_message.delete()
        await ctx.send(file=discord.File(stats_image_file, "stats.jpg"))
        # Send the promotional message
        

# /cogs/stats.py

    @commands.command(name="compare2")
    async def compare(self, ctx, player1: discord.Member, player2: discord.Member):
        """
        Compare the stats of two players with visual highlights.
        """
        guild_id = str(ctx.guild.id)
        self.server_stats = self.load_json(STATS_FILE)

        if guild_id not in self.server_stats:
            await ctx.send("❌ No stats found for this server.")
            return

        player1_id = str(player1.id)
        player2_id = str(player2.id)

        if player1_id not in self.server_stats[guild_id] or player2_id not in self.server_stats[guild_id]:
            await ctx.send("❌ Stats not found for one or both players.")
            return

        stats1 = self.server_stats[guild_id][player1_id]
        stats2 = self.server_stats[guild_id][player2_id]

        p1_leads = 0
        p2_leads = 0

        def highlight(val1, val2, lower_better=False):
            nonlocal p1_leads, p2_leads
            if val1 > val2:
                if not lower_better:
                    p1_leads += 1
                    return f"{val1} 🟩", f"{val2}"
                else:
                    p2_leads += 1
                    return f"{val1}", f"{val2} 🟩"
            elif val2 > val1:
                if not lower_better:
                    p2_leads += 1
                    return f"{val1}", f"{val2} 🟩"
                else:
                    p1_leads += 1
                    return f"{val1} 🟩", f"{val2}"
            return f"{val1}", f"{val2}"

        p1_goals, p2_goals = highlight(stats1['goals'], stats2['goals'])
        p1_assists, p2_assists = highlight(stats1['assists'], stats2['assists'])
        p1_shots, p2_shots = highlight(stats1['shots_taken'], stats2['shots_taken'])
        p1_dribbles, p2_dribbles = highlight(stats1['successful_dribbled'], stats2['successful_dribbled'])
        p1_passes, p2_passes = highlight(stats1['passes'], stats2['passes'])
        p1_pos_won, p2_pos_won = highlight(stats1['possession_won'], stats2['possession_won'])
        p1_pos_lost, p2_pos_lost = highlight(stats1['possession_lost'], stats2['possession_lost'], lower_better=True)
        p1_fouls, p2_fouls = highlight(stats1['fouls'], stats2['fouls'], lower_better=True)

        fp1 = self.calculate_fantasy_points(stats1)
        fp2 = self.calculate_fantasy_points(stats2)
        fp1_str, fp2_str = highlight(round(fp1, 2), round(fp2, 2))

        embed = discord.Embed(
            title=f"⚔️ Player Comparison: {player1.display_name} vs {player2.display_name}",
            color=discord.Color.gold(),
        )

        embed.add_field(
            name=f"**{player1.display_name}**",
            value=(
                f"Goals: {p1_goals}\n"
                f"Assists: {p1_assists}\n"
                f"Shots Taken: {p1_shots}\n"
                f"Successful Dribbles: {p1_dribbles}\n"
                f"Passes: {p1_passes}\n"
                f"Possession Won: {p1_pos_won}\n"
                f"Possession Lost: {p1_pos_lost}\n"
                f"Fouls: {p1_fouls}\n"
                f"Fantasy Points: {fp1_str}"
            ),
            inline=True,
        )

        embed.add_field(
            name=f"**{player2.display_name}**",
            value=(
                f"Goals: {p2_goals}\n"
                f"Assists: {p2_assists}\n"
                f"Shots Taken: {p2_shots}\n"
                f"Successful Dribbles: {p2_dribbles}\n"
                f"Passes: {p2_passes}\n"
                f"Possession Won: {p2_pos_won}\n"
                f"Possession Lost: {p2_pos_lost}\n"
                f"Fouls: {p2_fouls}\n"
                f"Fantasy Points: {fp2_str}"
            ),
            inline=True,
        )

        embed.add_field(
            name="🏆 Summary",
            value=(
                f"{player1.display_name} leads in {p1_leads} stats.\n"
                f"{player2.display_name} leads in {p2_leads} stats."
            ),
            inline=False
        )

        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Stats2Cog(bot))


