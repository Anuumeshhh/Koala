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





# File Paths
IMAGE_USAGE_FILE = Path("cogs/json/image_usage.json")  # File to track image usage

# File Paths
STATS_FILE = Path("cogs/json/stats.json")
EMBED_IMAGES_FILE = Path("cogs/json/embed_images_combine.json")

IMAGE_FILE = Path("cogs/json/embed_images_combine.json")  # Path to store image/thumbnail URLs
STATS_FILES = {
    "stats1": Path("cogs/json/stats.json"),
    "stats2": Path("cogs/json/stats2.json"),
    "stats3": Path("cogs/json/stats3.json"),
    "stats4": Path("cogs/json/stats4.json"),
    "stats5": Path("cogs/json/stats5.json"),
}

STAT_LABELS_FILE = Path("cogs/json/stat_labels.json")


class Stats_combineCog(commands.Cog):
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
        """
        Save embed images to the image file.
        """
        self.save_json(IMAGE_FILE, self.embed_images)
    
    
    def calculate_fantasy_points(self, stats: dict) -> float:
        """
        Calculate fantasy points based on the provided stats.
        Fantasy Points Formula:
        goals*25 + assists*8.5 + shots_taken*5.5 + successful_dribbled*6.5
        + passes*2.5 + possession_won*9.5 - possession_lost*7.5
        """
        return (
            stats["goals"] * 26 +
            stats["assists"] * 6.75 +
            stats["shots_taken"] * 0.5 +
            stats["successful_dribbled"] * 6.5 +
            stats["passes"] * 6.5 +
            stats["possession_won"] * 6.75 -
            stats["possession_lost"] * 6.25 -
            stats["fouls"] * 6.5 + 
            stats["fouls_earned"] * 6.5 +
            stats["saves"] * 7
        )
    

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
    
# -----------------------EMBED SET IMAGE IN STATS-------------------------------------
    
    @commands.command(name="embed_set_image_combine",  aliases=["esic"])
    @commands.has_permissions(administrator=True)
    async def embed_set_image(self, ctx, link: str):
        """
        Set the image URL for stats embeds in the current server.
        """
        guild_id = str(ctx.guild.id)
        self.embed_images.setdefault(guild_id, {})["image"] = link
        self.save_images()
        await ctx.send("✅ Embed image has been set successfully!")
    
    @commands.command(name="embed_set_thumbnail_combine", aliases=["estc"])
    @commands.has_permissions(administrator=True)
    async def embed_set_thumbnail(self, ctx, link: str):
        """
        Set the thumbnail URL for stats embeds in the current server.
        """
        guild_id = str(ctx.guild.id)
        self.embed_images.setdefault(guild_id, {})["thumbnail"] = link
        self.save_images()
        await ctx.send("✅ Embed thumbnail has been set successfully!")

    @commands.command(name="embed_delete_image_combine", aliases=["edic"])
    @commands.has_permissions(administrator=True)
    async def embed_delete_image(self, ctx):
        """
        Delete the embed image for the current server.
        """
        guild_id = str(ctx.guild.id)

        if guild_id in self.embed_images and "image" in self.embed_images[guild_id]:
            del self.embed_images[guild_id]["image"]
            self.save_images()
            await ctx.send("✅ Embed image has been deleted successfully!")
        else:
            await ctx.send("❌ No embed image is set for this server.")

    @commands.command(name="embed_delete_thumbnail_combine", aliases=["edtc"])
    @commands.has_permissions(administrator=True)
    async def embed_delete_thumbnail(self, ctx):
        """
        Delete the embed thumbnail for the current server.
        """
        guild_id = str(ctx.guild.id)

        if guild_id in self.embed_images and "thumbnail" in self.embed_images[guild_id]:
            del self.embed_images[guild_id]["thumbnail"]
            self.save_images()
            await ctx.send("✅ Embed thumbnail has been deleted successfully!")
        else:
            await ctx.send("❌ No embed thumbnail is set for this server.")

# ----------------------- STATS COMMANDS ---------------------------------------------------
    

    @commands.command(name="stats_combine", aliases=["statsc"])
    async def stats_combine(self, ctx, user: Union[discord.Member, discord.User] = None):
        """
        Display combined football stats for a user from all stat files.
        """
        if user is None:
            user = ctx.author

        user_id = str(user.id)
        guild_id = str(ctx.guild.id)

        # Combine all stats files
        combined_stats = {}
        for stats_path in STATS_FILES.values():
            stats_data = self.load_json(stats_path)
            if guild_id in stats_data and user_id in stats_data[guild_id]:
                user_stats = stats_data[guild_id][user_id]
                for key, value in user_stats.items():
                    combined_stats[key] = combined_stats.get(key, 0) + value

        if not combined_stats:
            await ctx.send(f"No stats found for **{user.name}#{user.discriminator}**.")
            return

        emoji = "<a:loading:1333038783347687514>"
        temp_message = await ctx.send(f"{emoji} Generating combined stats...")

        fantasy_points = self.calculate_fantasy_points(combined_stats)

        background_path = random.choice(self.background_images)
        print(f"Selected background image: {background_path}")

        stats_image_file = await self.generate_stats_image(
            user, user.name, combined_stats, fantasy_points, ctx.guild.name, guild_id, background_path
        )
        if stats_image_file is None:
            await temp_message.edit(content="❌ Failed to generate stats image.")
            return

        await temp_message.delete()

        embed = discord.Embed(
            title=f"⚽ Combined Stats for {user.display_name}",
            description=f"**```\nFantasy Points: {fantasy_points:.2f}\n```**",
            color=discord.Color.from_rgb(32, 138, 174)
        )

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
                f"Matches Played: {combined_stats.get('matches', 0)}\n"
                f"Goals: {combined_stats.get('goals', 0)}\t | Assists: {combined_stats.get('assists', 0)}\n"
                f"Fouls: {combined_stats.get('fouls', 0)}\t | Fouls earned: {combined_stats.get('fouls_earned', 0)}\n"
                f"```**"
            ),
            inline=False,
        )

        embed.add_field(
            name="⚽ Shooting Stats",
            value=(
                f"**```python\n"
                f"Shots Taken: {combined_stats.get('shots_taken', 0)}\n"
                f"Successful Dribbles: {combined_stats.get('successful_dribbled', 0)}\n"
                f"```**"
            ),
            inline=False,
        )

        embed.add_field(
            name="📍 Possession & Passing",
            value=(
                f"**```python\n"
                f"Passes: {combined_stats.get('passes', 0)}\n"
                f"Possession \n[Won: {combined_stats.get('possession_won', 0)}"
                f"\t | Lost: {combined_stats.get('possession_lost', 0)}]\n"
                f"Saves: {combined_stats.get('saves', 0)}\n"
                f"```**"
            ),
            inline=False,
        )

        stats_message = await ctx.send(embed=embed)
        await stats_message.add_reaction("📸")

        def check(reaction, reactor):
            return (
                reactor == ctx.author
                and str(reaction.emoji) == "📸"
                and reaction.message.id == stats_message.id
            )

        try:
            reaction, reactor = await self.bot.wait_for("reaction_add", timeout=60.0, check=check)
        except asyncio.TimeoutError:
            await stats_message.clear_reaction("📸")
            return

        loading_message = await ctx.send("<a:loading:1333038783347687514> Generating photo...")
        await stats_message.delete()
        await loading_message.delete()
        await ctx.send(file=discord.File(stats_image_file, "stats.jpg"))

    @commands.command(name="compare_combine")
    async def compare_combine(self, ctx, player1: discord.Member, player2: discord.Member):
        """
        Compare combined stats of two players across stats1 to stats5.
        """
        guild_id = str(ctx.guild.id)
        server_stats = self.load_all_stats()

        if guild_id not in server_stats:
            await ctx.send("❌ No stats found for this server.")
            return

        player1_id = str(player1.id)
        player2_id = str(player2.id)

        if player1_id not in server_stats[guild_id] or player2_id not in server_stats[guild_id]:
            await ctx.send("❌ Stats not found for one or both players.")
            return

        stats1 = server_stats[guild_id][player1_id]
        stats2 = server_stats[guild_id][player2_id]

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

        # Compare stats
        p1_goals, p2_goals = highlight(stats1.get('goals', 0), stats2.get('goals', 0))
        p1_assists, p2_assists = highlight(stats1.get('assists', 0), stats2.get('assists', 0))
        p1_shots, p2_shots = highlight(stats1.get('shots_taken', 0), stats2.get('shots_taken', 0))
        p1_dribbles, p2_dribbles = highlight(stats1.get('successful_dribbled', 0), stats2.get('successful_dribbled', 0))
        p1_passes, p2_passes = highlight(stats1.get('passes', 0), stats2.get('passes', 0))
        p1_pos_won, p2_pos_won = highlight(stats1.get('possession_won', 0), stats2.get('possession_won', 0))
        p1_pos_lost, p2_pos_lost = highlight(stats1.get('possession_lost', 0), stats2.get('possession_lost', 0), lower_better=True)
        p1_fouls, p2_fouls = highlight(stats1.get('fouls', 0), stats2.get('fouls', 0), lower_better=True)

        fp1 = self.calculate_fantasy_points(stats1)
        fp2 = self.calculate_fantasy_points(stats2)
        fp1_str, fp2_str = highlight(round(fp1, 2), round(fp2, 2))

        embed = discord.Embed(
            title=f"⚔️ Combined Comparison: {player1.display_name} vs {player2.display_name}",
            color=discord.Color.dark_gold(),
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
            value=(f"{player1.display_name} leads in {p1_leads} stats.\n"
                f"{player2.display_name} leads in {p2_leads} stats."),
            inline=False
        )

        await ctx.send(embed=embed)


    


async def setup(bot):
    await bot.add_cog(Stats_combineCog(bot))