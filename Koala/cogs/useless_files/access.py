import discord
from discord.ext import commands
import json
from pathlib import Path


ACCESS_FILE = Path("cogs/json/access.json")
ACCESS_FILE2= Path("cogs/json/access2.json")


class AccessCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.allowed_guilds = self.load_json(ACCESS_FILE)
        self.allowed_guilds2 = self.load_json(ACCESS_FILE2)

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

    # Grant Access
    @commands.command(name="access", aliases=["ac"])
    @commands.is_owner()
    async def access(self, ctx, guild_id: int):
        """
        Grant access to a specified guild for using the stats system.
        """
        guild_id_str = str(guild_id)

        if guild_id_str in self.allowed_guilds:
            await ctx.send(f"✅ Guild `{guild_id}` already has access!")
            return

        self.allowed_guilds[guild_id_str] = True
        self.save_json(ACCESS_FILE, self.allowed_guilds)
        await ctx.send(f"✅ Guild `{guild_id}` has been granted access to the stats system!")
    
    @commands.command(name="access2", aliases=["ac2"])
    @commands.is_owner()
    async def access2(self, ctx, guild_id: int):
        """
        Grant access to a specified guild for using the stats system.
        """
        guild_id_str = str(guild_id)

        if guild_id_str in self.allowed_guilds2:
            await ctx.send(f"✅ Guild `{guild_id}` already has access!")
            return

        self.allowed_guilds[guild_id_str] = True
        self.save_json(ACCESS_FILE2, self.allowed_guilds)
        await ctx.send(f"✅ Guild `{guild_id}` has been granted access to the stats system!")


    # Revoke Access
    @commands.command(name="removeaccess", aliases=["ra"])
    @commands.is_owner()
    async def removeaccess(self, ctx, guild_id: int):
        """
        Revoke access from the specified guild.
        """
        guild_id_str = str(guild_id)

        if guild_id_str not in self.allowed_guilds:
            await ctx.send(f"❌ Guild `{guild_id}` does not have access.")
            return

        del self.allowed_guilds[guild_id_str]
        self.save_json(ACCESS_FILE, self.allowed_guilds)
        await ctx.send(f"✅ Guild `{guild_id}` has been removed from the access list.")

    # List Access
    @commands.command(name="listaccess", aliases=["la"])
    @commands.is_owner()
    async def listaccess(self, ctx):
        """
        List all guilds with access, including names and invite links.
        """
        if not self.allowed_guilds:
            await ctx.send("❌ No servers currently have access.")
            return

        embed = discord.Embed(
            title="📋 Servers with Access",
            color=discord.Color.green(),
        )

        description_lines = []

        for guild_id in self.allowed_guilds.keys():
            guild = self.bot.get_guild(int(guild_id))
            if guild:
                # Create an invite link if the bot has permissions
                try:
                    invite = await guild.text_channels[0].create_invite(
                        max_age=0, max_uses=1, reason="Access List Display"
                    )
                    invite_link = invite.url
                except discord.Forbidden:
                    invite_link = "❌ No Invite Permission"

                # Format Server Info
                description_lines.append(
                    f"• **{guild.name}** (ID: `{guild_id}`)\n"
                    f"  🔗 [Invite Link]({invite_link})"
                )
            else:
                description_lines.append(f"• Unknown Server (ID: `{guild_id}`)")

        embed.description = "\n\n".join(description_lines)
        await ctx.send(embed=embed)


# Setup the Cog
async def setup(bot):
    await bot.add_cog(AccessCog(bot))
