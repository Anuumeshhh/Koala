# File: cogs/points_table.py

import discord
from discord.ext import commands
from discord.ui import Select, View
import json
import os

DATA_FILE = os.path.join(os.path.dirname(__file__), "points.json")
IMAGE_FILE = os.path.join(os.path.dirname(__file__), "table_image.json")
ALLOWED_GUILD_ID = 1309173138256297996 # replace with your server's ID
ALLOWED_USER_ID = 725021137855184957

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_data(data):
    with open(DATA_FILE, 'w') as f:
        json.dump(data, f, indent=4)

def load_image_data():
    if os.path.exists(IMAGE_FILE):
        with open(IMAGE_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_image_data(data):
    with open(IMAGE_FILE, 'w') as f:
        json.dump(data, f, indent=4)

class PointsTable(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.groups = load_data()
        self.image_data = load_image_data()

    @commands.command(name="createpoints")
    @commands.has_permissions(administrator=True)  
    async def create_points(self, ctx):
        await ctx.send("How many groups do you want to create?")

        def check(m):
            return m.author == ctx.author and m.channel == ctx.channel

        msg = await self.bot.wait_for('message', check=check)
        try:
            num_groups = int(msg.content)
        except ValueError:
            return await ctx.send("Invalid number.")

        self.groups.clear()
        for i in range(1, num_groups + 1):
            group_name = f"Group {chr(64+i)}"
            self.groups[group_name] = []

        save_data(self.groups)
        await ctx.send(f"Created {num_groups} groups: {', '.join(self.groups.keys())}")

    @commands.command(name="addteams")
    @commands.has_permissions(administrator=True)   
    async def add_teams(self, ctx):
        if not self.groups:
            return await ctx.send("Run +createpoints first.")

        for group in self.groups:
            await ctx.send(f"Enter team names for {group}, separated by commas:")
            def check(m):
                return m.author == ctx.author and m.channel == ctx.channel

            msg = await self.bot.wait_for('message', check=check)
            teams = [t.strip() for t in msg.content.split(",") if t.strip()]

            self.groups[group] = [{
                "name": team,
                "played": 0,
                "win": 0,
                "loss": 0,
                "draw": 0,
                "goals_scored": 0,
                "goals_conceded": 0,
                "diff": 0,
                "points": 0
            } for team in teams]

        save_data(self.groups)
        await ctx.send("Teams added successfully to all groups.")

    @commands.command(name="resetpoints")
    @commands.has_permissions(administrator=True)
    async def reset_points(self, ctx):
        for group in self.groups:
            for team in self.groups[group]:
                for stat in team:
                    if stat != "name":
                        team[stat] = 0 if stat != "diff" else 0
        save_data(self.groups)
        await ctx.send("Points table has been reset.")

    @commands.command(name="updatepoints")
    async def update_points(self, ctx):
        if not (ctx.author.guild_permissions.administrator or ctx.author.id == ALLOWED_USER_ID):
            await ctx.send("❌ You do not have permission to use this command.")
            return

        if not self.groups:
            return await ctx.send("No groups found. Run +createpoints and +addteams first.")

        class GroupSelect(Select):
            def __init__(self, cog):
                self.cog = cog
                super().__init__(
                    placeholder="Select a group",
                    options=[discord.SelectOption(label=g) for g in self.cog.groups.keys()]
                )

            async def callback(self, interaction: discord.Interaction):
                selected_group = self.values[0]
                team_names = [team["name"] for team in self.cog.groups[selected_group]]

                class TeamSelect(Select):
                    def __init__(self, cog, selected_group):
                        self.cog = cog
                        self.selected_group = selected_group
                        super().__init__(
                            placeholder="Select a team",
                            options=[discord.SelectOption(label=t) for t in team_names]
                        )

                    async def callback(self, inter2: discord.Interaction):
                        selected_team = self.values[0]
                        await inter2.response.send_message(f"Enter goals scored and goals conceded for {selected_team}, separated by comma:")

                        def check(m):
                            return m.author == ctx.author and m.channel == ctx.channel

                        try:
                            msg = await self.cog.bot.wait_for('message', check=check, timeout=60)
                            scored, conceded = map(int, msg.content.strip().split(','))
                        except Exception:
                            await ctx.send("Invalid format or timeout. Please use this format: 3,1")
                            return

                        team_list = self.cog.groups[self.selected_group]
                        for team in team_list:
                            if team["name"] == selected_team:
                                team["played"] += 1
                                team["goals_scored"] += scored
                                team["goals_conceded"] += conceded
                                team["diff"] = team["goals_scored"] - team["goals_conceded"]
                                if scored > conceded:
                                    team["win"] += 1
                                    team["points"] += 3
                                elif scored == conceded:
                                    team["draw"] += 1
                                    team["points"] += 1
                                else:
                                    team["loss"] += 1
                        save_data(self.cog.groups)
                        await ctx.send(f"Updated stats for {selected_team} in {self.selected_group}.")

                view2 = View(timeout=60)
                view2.add_item(TeamSelect(self.cog, selected_group))
                await interaction.response.send_message("Select a team:", view=view2)

        view = View(timeout=60)
        view.add_item(GroupSelect(self))
        await ctx.send("Select a group to update team points:", view=view)

    @commands.command(name="updatetable_image")
    @commands.has_permissions(administrator=True)
    async def update_table_image(self, ctx, image_url: str):
        if not self.groups:
            return await ctx.send("No groups available. Create groups first.")

        class GroupSelect(Select):
            def __init__(self, cog, url):
                self.cog = cog
                self.url = url
                super().__init__(
                    placeholder="Choose group",
                    options=[discord.SelectOption(label=g) for g in self.cog.groups.keys()]
                )

            async def callback(self, interaction: discord.Interaction):
                group = self.values[0]
                self.cog.image_data[group] = self.url
                save_image_data(self.cog.image_data)
                await interaction.response.send_message(f"✅ Image URL saved for {group}.", ephemeral=True)

        view = View(timeout=60)
        view.add_item(GroupSelect(self, image_url))
        await ctx.send("Select a group to assign the image:", view=view)

    @commands.command(name="showtablebokachoda")
    async def show_table(self, ctx):
        if ctx.guild.id != ALLOWED_GUILD_ID:
            return

        if not self.groups:
            return await ctx.send("No groups available.")

        class GroupSelect(Select):
            def __init__(self, cog):
                self.cog = cog
                super().__init__(
                    placeholder="Select group to view image",
                    options=[discord.SelectOption(label=g) for g in self.cog.groups.keys()]
                )

            async def callback(self, interaction: discord.Interaction):
                group = self.values[0]
                url = self.cog.image_data.get(group)
                if url:
                    await interaction.response.send_message(url)
                else:
                    await interaction.response.send_message(f"❌ No image set for {group}.")

        view = View(timeout=60)
        view.add_item(GroupSelect(self))
        await ctx.send("Select group to show table image:", view=view)

    @commands.command(name="showtable")
    async def show_table_raw(self, ctx):
        if ctx.guild.id != ALLOWED_GUILD_ID:
            return

        if not self.groups:
            return await ctx.send("No data found.")

        for group, teams in self.groups.items():
            header = f"Points Table - {group}"
            table = """```
Team        P  W  D  L  GF  GA  GD  Pts
-------------------------------------
"""
            sorted_teams = sorted(teams, key=lambda x: (-x['points'], -x['diff'], -x['goals_scored']))
            for team in sorted_teams:
                table += f"{team['name'][:10].ljust(10)} {team['played']:>2} {team['win']:>2} {team['draw']:>2} {team['loss']:>2} {team['goals_scored']:>3} {team['goals_conceded']:>3} {team['diff']:>3} {team['points']:>3}\n"
            table += "```"
            await ctx.send(f"**{header}**\n{table}")

async def setup(bot):
    await bot.add_cog(PointsTable(bot))