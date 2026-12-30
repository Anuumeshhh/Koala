import discord
from discord.ext import commands
from discord.ui import View, Select
from discord import SelectOption
from PIL import Image, ImageDraw, ImageFont
import io
import os
import json
from cogs.stats_files.stats import StatsCog
import zipfile




class LeaderboardImageCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.server_stats = self.load_json("cogs/stats.json")
        



        # Preload fonts (ensure the paths are correct)
        try:
            self.font_text = ImageFont.truetype("ComicSansMS3.ttf", 36)
        except Exception as e:
            print(f"Error loading fonts: {e}")
            self.font_text = None

        # Preload templates for two stat types
        self.templates = {
            "matches": "cogs/images/matches.png",
            "goals": "cogs/images/goals.png",
            "assists": "cogs/images/assists.png",
            "shots_taken": "cogs/images/shots.png",
            "successful_dribbled": "cogs/images/dribble.png",
            "passes": "cogs/images/pass.png",
            "possession_won": "cogs/images/posswon.png",
            "possession_lost": "cogs/images/posslost.png",
            "fantasy_points": "cogs/images/fantasy.png"
        }

    def load_json(self, path):
        """Load JSON data from a file with error handling."""
        try:
            if not os.path.exists(path):
                print(f"File not found: {path}")
                return {}
            with open(path, "r") as file:
                return json.load(file)
        except (json.JSONDecodeError, FileNotFoundError) as e:
            print(f"Error loading JSON from {path}: {e}")
            return {}
    
    # Access the calculate_fantasy_points method from StatsCog
    def calculate_fantasy_points(self, stats: dict) -> float:
        stats_cog = self.bot.get_cog("StatsCog")
        if stats_cog:
            return stats_cog.calculate_fantasy_points(stats)
        raise AttributeError("StatsCog is not loaded. Ensure StatsCog is loaded and accessible.")



    @commands.command(name="debug_stats")
    async def debug_stats(self, ctx):
        """
        Send the server stats as a .txt file for debugging purposes.
        """
        guild_id = str(ctx.guild.id)
        stats = self.server_stats.get(guild_id)

        if stats:
            # Convert stats to a JSON string
            stats_text = json.dumps(stats, indent=4)

            # Create an in-memory text file
            buffer = io.BytesIO(stats_text.encode("utf-8"))

            # Reset the buffer's position to the start
            buffer.seek(0)

            # Send the file
            file = discord.File(buffer, filename=f"{guild_id}_stats.txt")
            await ctx.send(
                content=f"Here are the stats for this server, {ctx.guild.name}:",
                file=file
            )
        else:
            await ctx.send("❌ No stats available for this server.")


    
    @commands.command(name="lbimage", aliases=["lbi"])
    async def lb_image(self, ctx, stat_type: str = "matches"):
        """
        Display the leaderboard as an image for the specified stat type.
        """
        guild_id = str(ctx.guild.id)

        if guild_id not in self.server_stats:
            await ctx.send("❌ No stats available for this server.")
            return

        if stat_type not in self.templates:
            await ctx.send("❌ Invalid stat type. Please choose 'matches' or 'goals'.")
            return

        leaderboard_data = self.get_leaderboard_data(guild_id, stat_type, 10)
        leaderboard_image = await self.generate_leaderboard_image(leaderboard_data, stat_type)
        file = discord.File(leaderboard_image, filename=f"{stat_type}_leaderboard.png")
        view = LeaderboardImageDropdownView(self, stat_type, ctx.author.id)
        await ctx.send(
        content="<a:loading:1333038783347687514> Here's the leaderboard image. Use the dropdown below to select a different stat type.",
        file=file,
        view=view
        )
        print(f"Server stats loaded: {self.server_stats}")
        print(f"Checking stats for guild_id: {guild_id}")



    def get_leaderboard_data(self, guild_id, stat_type, limit):
        """
        Retrieve and sort leaderboard data for the specified stat type and server.
        Supports fantasy points calculation and handles missing data gracefully.
        """
        # Reload stats from the JSON file to ensure updated data
        self.server_stats = self.load_json("cogs/stats.json")

        # Check if the guild has stats data
        guild_stats = self.server_stats.get(guild_id, {})
        if not guild_stats:
            print(f"No stats found for guild_id: {guild_id}")
            return []

        leaderboard = []

        for user_id, stats in guild_stats.items():
            # Calculate fantasy points if requested, otherwise get the specific stat
            if stat_type == "fantasy_points":
                points = self.calculate_fantasy_points(stats)
            else:
                points = stats.get(stat_type, 0)

            leaderboard.append((user_id, points))

        # Sort by points in descending order and limit results
        leaderboard.sort(key=lambda x: x[1], reverse=True)
        return leaderboard[:limit]

    
    async def generate_leaderboard_image(self, leaderboard_data, stat_type) -> io.BytesIO:
        """
        Generate an image displaying the leaderboard using a preloaded template.
        """
        template_path = self.templates.get(stat_type)
        if not template_path or not os.path.exists(template_path):
            raise FileNotFoundError(f"Template for {stat_type} not found at {template_path}")

        # Load the template image
        img = Image.open(template_path).convert("RGBA")
        draw = ImageDraw.Draw(img)

        # Ensure fonts are loaded
        if not self.font_text:
            raise FileNotFoundError("Font file is missing or failed to load.")

        # Customize text layout for each stat type
        if stat_type == "matches":
            self.draw_matches_leaderboard(draw, leaderboard_data)
        elif stat_type == "goals":
            self.draw_goals_leaderboard(draw, leaderboard_data)
        elif stat_type == "assists":
            self.draw_assists_leaderboard(draw, leaderboard_data)
        elif stat_type == "shots_taken":
            self.draw_shots_leaderboard(draw, leaderboard_data)
        elif stat_type == "successful_dribbled":
            self.draw_dribble_leaderboard(draw, leaderboard_data)
        elif stat_type == "passes":
            self.draw_pass_leaderboard(draw, leaderboard_data)
        elif stat_type == "possession_won":
            self.draw_possession_won_leaderboard(draw, leaderboard_data)
        elif stat_type == "possession_lost":
            self.draw_possession_lost_leaderboard(draw, leaderboard_data)
        elif stat_type == "fantasy_points":
            self.draw_fantasy_points_leaderboard(draw, leaderboard_data)
        else:
            raise ValueError(f"Unsupported stat type: {stat_type}")

        # Save the image to an in-memory file
        image_file = io.BytesIO()
        img.save(image_file, format="PNG")
        image_file.seek(0)
        return image_file

    def draw_fantasy_points_leaderboard(self, draw, leaderboard_data):
        # Draw the leaderboard for fantasy points
        white = (255, 255, 255)
        black = (0, 0, 0)
        yellow = (255, 255, 0)
        cyan = (0, 255, 255)
        deepblue=(0, 0, 139)
        peace=(0, 255, 127)
        lightred=(255, 99, 71)
        lightgreen=(144, 238, 144)
        pink=(255, 192, 203)
        green=(0, 255, 0)
        red=(255, 0, 0)
        algerian=ImageFont.truetype("ALGERIA.ttf", 172)
        matchesfont=ImageFont.truetype("Montserrat-Bold.ttf", 122)
        raleway=ImageFont.truetype("Raleway-Bold.ttf", 122)


        """
        Draw the leaderboard data on the matches template.
        """

        for rank, (user_id, value) in enumerate(leaderboard_data, start=1):
            y_offset = 465 + (rank*120)  # Adjust spacing for matches template
            draw.text((149, y_offset), f"{rank}", font=matchesfont, fill=yellow)
            user = self.bot.get_user(int(user_id))
            username = user.name if user else f"User {user_id}"
            draw.text((649, y_offset), username, font=matchesfont, fill=white)
            draw.text((2979, y_offset), str(value), font=matchesfont, fill=peace)
            draw.text((59, 465), text='RANK', font=raleway, fill=lightred)
            draw.text((1359, 465), text='NAME', font=raleway, fill=green)
            draw.text((3059, 465), text='#', font=raleway, fill=red)


    def draw_matches_leaderboard(self, draw, leaderboard_data):
        white = (255, 255, 255)
        black = (0, 0, 0)
        yellow = (255, 255, 0)
        cyan = (0, 255, 255)
        deepblue=(0, 0, 139)
        peace=(0, 255, 127)
        lightred=(255, 99, 71)
        pink=(255, 192, 203)
        green=(0, 255, 0)
        red=(255, 0, 0)
        algerian=ImageFont.truetype("ALGERIA.ttf", 172)
        matchesfont=ImageFont.truetype("Montserrat-Bold.ttf", 122)
        raleway=ImageFont.truetype("Raleway-Bold.ttf", 122)
        

        """
        Draw the leaderboard data on the matches template.
        """

        for rank, (user_id, value) in enumerate(leaderboard_data, start=1):
            y_offset = 465 + (rank*120)  # Adjust spacing for matches template
            draw.text((149, y_offset), f"{rank}", font=matchesfont, fill=yellow)
            user = self.bot.get_user(int(user_id))
            username = user.name if user else f"User {user_id}"
            draw.text((649, y_offset), username, font=matchesfont, fill=black)
            draw.text((3049, y_offset), str(value), font=matchesfont, fill=black)
            draw.text((59, 465), text='RANK', font=raleway, fill=green)
            draw.text((1359, 465), text='NAME', font=raleway, fill=black)
            draw.text((3059, 465), text='#', font=raleway, fill=white)
 

    def draw_goals_leaderboard(self, draw, leaderboard_data):
        white = (255, 255, 255)
        black = (0, 0, 0)
        yellow = (255, 255, 0)
        cyan = (0, 255, 255)
        deepblue=(0, 0, 139)
        lightgreen=(144, 238, 144)
        lightred=(255, 99, 71)
        peace=(0, 255, 127)
        algerian=ImageFont.truetype("ALGERIA.ttf", 172)
        font=ImageFont.truetype("Montserrat-Bold.ttf", 122)
        raleway=ImageFont.truetype("Raleway-Bold.ttf", 122)

        """
        Draw the leaderboard data on the goals template.
        """
        for rank, (user_id, value) in enumerate(leaderboard_data, start=1):
            y_offset = 465 + (rank * 120)  # Adjust spacing for goals template
            draw.text((149, y_offset), f"{rank}", font=font, fill=(255, 255, 255))
            user = self.bot.get_user(int(user_id))
            username = user.name if user else f"User {user_id}"
            draw.text((649, y_offset), username, font=font, fill=cyan)
            draw.text((3049, y_offset), str(value), font=font, fill=yellow)
            draw.text((59, 465), text='RANK', font=raleway, fill=lightgreen)
            draw.text((1359, 465), text='NAME', font=raleway, fill=peace)
            draw.text((3059, 465), text='#', font=raleway, fill=lightred)
    
    def draw_assists_leaderboard(self, draw, leaderboard_data):
        white = (255, 255, 255)
        black = (0, 0, 0)
        yellow = (255, 255, 0)
        cyan = (0, 255, 255)
        deepblue=(0, 0, 139)
        peace=(0, 255, 127)
        lightred=(255, 99, 71)
        pink=(255, 192, 203)
        green=(0, 255, 0)
        red=(255, 0, 0)
        lightgreen=(144, 238, 144)
        algerian=ImageFont.truetype("ALGERIA.ttf", 172)
        matchesfont=ImageFont.truetype("Montserrat-Bold.ttf", 122)
        raleway=ImageFont.truetype("Raleway-Bold.ttf", 122)
        

        """

        Draw the leaderboard data on the matches template.
        """
        for rank, (user_id, value) in enumerate(leaderboard_data, start=1):
            y_offset = 465 + (rank * 120)  # Adjust spacing for matches template
            draw.text((149, y_offset), f"{rank}", font=matchesfont, fill=cyan)
            user = self.bot.get_user(int(user_id))
            username = user.name if user else f"User {user_id}"
            draw.text((649, y_offset), username, font=matchesfont, fill=white)
            draw.text((3049, y_offset), str(value), font=matchesfont, fill=peace)
            draw.text((59, 465), text='RANK', font=raleway, fill=lightgreen)
            draw.text((1359, 465), text='NAME', font=raleway, fill=yellow)
            draw.text((3059, 465), text='#', font=raleway, fill=lightred)


    def draw_shots_leaderboard(self, draw, leaderboard_data):
        white = (255, 255, 255)
        black = (0, 0, 0)
        yellow = (255, 255, 0)
        cyan = (0, 255, 255)
        deepblue=(0, 0, 139)
        lightgreen=(144, 238, 144)
        lightred=(255, 99, 71)
        peace=(0, 255, 127)
        algerian=ImageFont.truetype("ALGERIA.ttf", 172)
        matchesfont=ImageFont.truetype("Montserrat-Bold.ttf", 122)
        raleway=ImageFont.truetype("Raleway-Bold.ttf", 122)
        

        """
        Draw the leaderboard data on the goals template.
        """
        for rank, (user_id, value) in enumerate(leaderboard_data, start=1):
            y_offset = 465 + (rank * 120)  # Adjust spacing for goals template
            draw.text((149, y_offset), f"{rank}", font=matchesfont, fill=(255, 255, 255))
            user = self.bot.get_user(int(user_id))
            username = user.name if user else f"User {user_id}"
            draw.text((649, y_offset), username, font=matchesfont, fill=peace)
            draw.text((3049, y_offset), str(value), font=matchesfont, fill=yellow)
            draw.text((59, 465), text='Rank', font=raleway, fill=cyan)
            draw.text((1359, 465), text='NAME', font=raleway, fill=white)
            draw.text((3059, 465), text='#', font=raleway, fill=lightred)

    def draw_dribble_leaderboard(self, draw, leaderboard_data):
        white = (255, 255, 255)
        black = (0, 0, 0)
        yellow = (255, 255, 0)
        cyan = (0, 255, 255)
        deepblue=(0, 0, 139)
        lightgreen=(144, 238, 144)
        lightred=(255, 99, 71)
        peace=(0, 255, 127)
        red=(255, 0, 0)
        algerian=ImageFont.truetype("ALGERIA.ttf", 172)
        matchesfont=ImageFont.truetype("Montserrat-Bold.ttf", 122)
        raleway=ImageFont.truetype("Raleway-Bold.ttf", 122)
        

        """

        Draw the leaderboard data on the matches template.
        """
        for rank, (user_id, value) in enumerate(leaderboard_data, start=1):
            y_offset = 465 + (rank * 120)  # Adjust spacing for matches template
            draw.text((149, y_offset), f"{rank}", font=matchesfont, fill=white)
            user = self.bot.get_user(int(user_id))
            username = user.name if user else f"User {user_id}"
            draw.text((649, y_offset), username, font=matchesfont, fill=red)
            draw.text((3049, y_offset), str(value), font=matchesfont, fill=peace)
            draw.text((59, 465), text='RANK', font=raleway, fill=lightgreen)
            draw.text((1359, 465), text='NAME', font=raleway, fill=yellow)
            draw.text((3059, 465), text='#', font=raleway, fill=lightred)
        
    def draw_pass_leaderboard(self, draw, leaderboard_data):
        white = (255, 255, 255)
        black = (0, 0, 0)
        yellow = (255, 255, 0)
        cyan = (0, 255, 255)
        deepblue=(0, 0, 139)
        lightgreen=(144, 238, 144)
        lightred=(255, 99, 71)
        peace=(0, 255, 127)
        algerian=ImageFont.truetype("ALGERIA.ttf", 172)
        matchesfont=ImageFont.truetype("Montserrat-Bold.ttf", 122)
        raleway=ImageFont.truetype("Raleway-Bold.ttf", 122)
        

        """

        Draw the leaderboard data on the matches template.
        """
        for rank, (user_id, value) in enumerate(leaderboard_data, start=1):
            y_offset = 465 + (rank * 120)  # Adjust spacing for matches template
            draw.text((149, y_offset), f"{rank}", font=matchesfont, fill=white)
            user = self.bot.get_user(int(user_id))
            username = user.name if user else f"User {user_id}"
            draw.text((649, y_offset), username, font=matchesfont, fill=cyan)
            draw.text((3049, y_offset), str(value), font=matchesfont, fill=peace)
            draw.text((59, 465), text='RANK', font=raleway, fill=lightgreen)
            draw.text((1359, 465), text='NAME', font=raleway, fill=yellow)
            draw.text((3059, 465), text='#', font=raleway, fill=lightred)

    def draw_possession_won_leaderboard(self, draw, leaderboard_data):
        white = (255, 255, 255)
        black = (0, 0, 0)
        yellow = (255, 255, 0)
        cyan = (0, 255, 255)
        deepblue=(0, 0, 139)
        lightgreen=(144, 238, 144)
        lightred=(255, 99, 71)
        peace=(0, 255, 127)
        algerian=ImageFont.truetype("ALGERIA.ttf", 172)
        matchesfont=ImageFont.truetype("Montserrat-Bold.ttf", 122)
        raleway=ImageFont.truetype("Raleway-Bold.ttf", 122)
        

        """

        Draw the leaderboard data on the matches template.
        """
        for rank, (user_id, value) in enumerate(leaderboard_data, start=1):
            y_offset = 465 + (rank * 120)  # Adjust spacing for matches template
            draw.text((149, y_offset), f"{rank}", font=matchesfont, fill=white)
            user = self.bot.get_user(int(user_id))
            username = user.name if user else f"User {user_id}"
            draw.text((649, y_offset), username, font=matchesfont, fill=cyan)
            draw.text((3049, y_offset), str(value), font=matchesfont, fill=peace)
            draw.text((59, 465), text='RANK', font=raleway, fill=lightgreen)
            draw.text((1359, 465), text='NAME', font=raleway, fill=yellow)
            draw.text((3059, 465), text='#', font=raleway, fill=lightred)
        
    def draw_possession_lost_leaderboard(self, draw, leaderboard_data):
        white = (255, 255, 255)
        black = (0, 0, 0)
        yellow = (255, 255, 0)
        cyan = (0, 255, 255)
        deepblue=(0, 0, 139)
        lightgreen=(144, 238, 144)
        lightred=(255, 99, 71)
        peace=(0, 255, 127)
        algerian=ImageFont.truetype("ALGERIA.ttf", 172)
        matchesfont=ImageFont.truetype("Montserrat-Bold.ttf", 122)
        raleway=ImageFont.truetype("Raleway-Bold.ttf", 122)
        

        """

        Draw the leaderboard data on the matches template.
        """
        for rank, (user_id, value) in enumerate(leaderboard_data, start=1):
            y_offset = 465 + (rank * 120)  # Adjust spacing for matches template
            draw.text((149, y_offset), f"{rank}", font=matchesfont, fill=white)
            user = self.bot.get_user(int(user_id))
            username = user.name if user else f"User {user_id}"
            draw.text((649, y_offset), username, font=matchesfont, fill=black)
            draw.text((3049, y_offset), str(value), font=matchesfont, fill=peace)
            draw.text((59, 465), text='RANK', font=raleway, fill=peace)
            draw.text((1359, 465), text='NAME', font=raleway, fill=cyan)
            draw.text((3059, 465), text='#', font=raleway, fill=lightred)

# Dropdown View for Leaderboard Image
class LeaderboardImageDropdownView(View):
    def __init__(self, cog, initial_stat, user_id):
        super().__init__()
        self.cog = cog
        self.stat_type = initial_stat
        self.user_id = user_id
        self.add_item(LeaderboardImageDropdown(self.cog, self.stat_type, self.user_id))
    
class LeaderboardImageDropdown(Select):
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
            SelectOption(label="Fantasy Points", value="fantasy_points", emoji="🌟"),
        ]
        super().__init__(placeholder="Select a stat to view the leaderboard...", min_values=1, max_values=1, options=options)

    async def callback(self, interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ You cannot interact with this dropdown.", ephemeral=True)
            return

        selected_stat = self.values[0]
        guild_id = str(interaction.guild.id)

        try:
            # Acknowledge the interaction
            await interaction.response.defer()

            # Generate leaderboard data and image
            leaderboard_data = self.cog.get_leaderboard_data(guild_id, selected_stat, 10)
            leaderboard_image = await self.cog.generate_leaderboard_image(leaderboard_data, selected_stat)

            file = discord.File(leaderboard_image, filename=f"{selected_stat}_leaderboard.png")

            # Create a new view for the updated stat type
            new_view = LeaderboardImageDropdownView(self.cog, selected_stat, self.user_id)
            await interaction.followup.edit_message(
                message_id=interaction.message.id, content=None, attachments=[file], view=new_view
            )
        except Exception as e:
            # Log the error and send a failure message
            print(f"Error in dropdown callback: {e}")
            await interaction.followup.send("❌ An error occurred while processing your request.", ephemeral=True)



async def setup(bot):
    await bot.add_cog(LeaderboardImageCog(bot))
