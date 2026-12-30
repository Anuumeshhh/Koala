from discord.ext import commands
import discord
from discord.ui import View, Select, Button

class HH(commands.Cog):
    """Help command with dropdown, intro, timeout, and user restriction."""

    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="help")
    async def help_command(self, ctx):
        """
        Custom help command with introduction, dropdown, and timeout.
        """
        embed = self.create_intro_embed()

        view = HelpDropdownView(self, ctx.author.id)
        view.message = await ctx.send(embed=embed, view=view)

    def create_intro_embed(self):
        """
        Create the introductory help embed with general details.
        """
        embed = discord.Embed(
            title="Welcome to the Help Menu",
            description=(
                "**For Stats access or any other queries:**\n"
                "📩 **DM the bot directly.**\n"
                "Your query will be addressed soon.\n\n"
                "📌 **Select a category from the dropdown below:**"
            ),
            color=discord.Color.blurple(),
        )
        embed.set_footer(text="Choose a category to explore available commands.")
        return embed


class HelpDropdownView(View):
    def __init__(self, cog, user_id):
        super().__init__(timeout=60)
        self.cog = cog
        self.user_id = user_id
        self.add_item(HelpDropdown(cog, user_id))
        self.add_item(BackButton(cog, user_id))

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True
        await self.message.edit(view=self)


class HelpDropdown(Select):
    def __init__(self, cog, user_id):
        self.cog = cog
        self.user_id = user_id

        options = [
            discord.SelectOption(label="General", description="General bot commands.", emoji="ℹ️"),
            discord.SelectOption(label="Stats, Lb, Image", description="Commands related to stats.", emoji="📊"),
            discord.SelectOption(label="Ad Menu", description="Commands related to advertisements.", emoji="📢"),
            discord.SelectOption(label="Admin", description="Commands related to images.", emoji="🖼️"),
        ]

        super().__init__(
            placeholder="Choose a category...",
            min_values=1,
            max_values=1,
            options=options
        )

    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                "❌ You cannot interact with this menu.", ephemeral=True
            )
            return

        category = self.values[0]

        # Command descriptions for each category
        categories = {
            "General": {
                "title": "General Commands",
                "description": "Basic bot functionality commands.",
                "commands": {
                    "help": "Show this help menu.",
                    "ping": "Check bot's latency.",
                    "invite": "Invite the bot in your server"
                },
                "color": discord.Color.purple(),
            },
            "Stats, Lb, Image": {
                "title": "Stats Menu",
                "description": "Commands related to statistics management.",
                "commands": {
                    "addstats/as": "Add stats for a user.(admin only)",
                    "removestats/rs": "Remove stats for a user.(admin only)",
                    "leaderboard/lb": "Show the leaderboard.",
                    "lbimage/lbi": "Show the leaderboard image.",
                    "stats": "Show stats of users who opted",
                    "compare":"`compare <user1> <user2>` - Compare stats of two users.",
                    "debug_stats": "Show all the players details.(admin only)",
                    "resetstats": "Reset server stats.(admin only)",
                    "playercount": "`playercount <serverid>` Show the player count.",


                },
                "color": discord.Color.blue(),
            },
            "Ad Menu": {
                "title": "Ad Menu",
                "description": "Commands related to advertisements.",
                "commands": {
                    "setadstats": "Set an ad for stats.(admin only)",
                    "setadlb": "Set an ad for leaderboards.(admin only)(working)",
                    "showad": "Show the current ad.(admin only)",
                    "Note": "This command will not work, as the work is in progress.",
                },
                "footer": "Note: This command will not work, as the work is in progress.",
                "color": discord.Color.green(),
            },
            "Admin": {
                "title": "Server Admin Commands",
                "description": "Commands related to image customization.",
                "commands": {
                    "setprefix": "`setprefix <prefix>` Set the command prefix.",
                    "embed_set_image/esi": "Set an embed image.",
                    "embed_set_thumbnail/est": "Set an embed thumbnail.",
                    "embed_delete_image/edi": "Delete the embed image.",
                    "embed_delete_thumbnail/edt": "Delete the embed thumbnail.",


                },
                "color": discord.Color.orange(),
            },
        }

        data = categories[category]
        embed = discord.Embed(
            title=data["title"],
            description=data["description"],
            color=data["color"]
        )
        embed.add_field(
            name=f"**{category} Commands**",
            value="\n".join(f"`{cmd}` - {desc}" for cmd, desc in data["commands"].items()),
            inline=False
        )
        embed.set_footer(text="DM Bot for help.")

        await interaction.response.edit_message(embed=embed, view=self.view)


class BackButton(Button):
    def __init__(self, cog, user_id):
        super().__init__(label="Back", style=discord.ButtonStyle.secondary)
        self.cog = cog
        self.user_id = user_id

    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                "❌ You cannot interact with this button.", ephemeral=True
            )
            return

        embed = self.cog.create_intro_embed()
        await interaction.response.edit_message(embed=embed, view=self.view)


async def setup(bot):
    await bot.add_cog(HH(bot))
