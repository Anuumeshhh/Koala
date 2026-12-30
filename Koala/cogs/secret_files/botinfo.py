import discord
from discord.ext import commands


class BotInfo(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="myservers", aliases=["servers"])
    @commands.is_owner()
    async def myservers(self, ctx):
        """
        List all servers where the bot is present.
        """
        server_list = [f"{guild.name} | Members: {guild.member_count}" for guild in self.bot.guilds]
        total_servers = len(self.bot.guilds)
        description = "\n".join(server_list) if server_list else "No servers found."

        embed = discord.Embed(
            title="📋 Servers Where Bot is Present",
            description=description,
            color=discord.Color.blue(),
        )
        embed.set_footer(text=f"Total Servers: {total_servers}")
        await ctx.send(embed=embed)
	
    
    @commands.command(name="botservers", aliases=["bs"])
    @commands.is_owner()
    async def botservers(self, ctx):
        """
        List servers where the bot is present along with invite links.
        """
        server_info = []

        for guild in self.bot.guilds:
            # Fetch the invite links for each server
            try:
                invites = await guild.invites()
                invite_link = invites[0].url if invites else "No Invite Link"
            except discord.Forbidden:
                invite_link = "Missing Permissions"

            server_info.append(
                f"**Server Name:** {guild.name}\n"
                f"**Server ID:** {guild.id}\n"
                f"**Owner:** {guild.owner}\n"
                f"**Members:** {guild.member_count}\n"
                f"**Invite Link:** {invite_link}\n"
                "----------------------------"
            )

        description = "\n".join(server_info) if server_info else "No servers found."

        embed = discord.Embed(
            title="📋 Servers Where Bot is Present",
            description=description,
            color=discord.Color.blue(),
        )
        embed.set_footer(text=f"Total Servers: {len(self.bot.guilds)}")
        await ctx.send(embed=embed)
    
    @commands.command(name="serverinfo")
    async def serverinfo(self, ctx):
        """
        Display detailed server information, including invite links.
        """
        guild = ctx.guild

        invite_links = await guild.invites()  # Requires 'Manage Server' permission
        invite_list = [f"[Invite]({invite.url}) by {invite.inviter}" for invite in invite_links]

        embed = discord.Embed(
            title=f"📊 Server Info: {guild.name}",
            color=discord.Color.green(),
        )
        embed.set_thumbnail(url=guild.icon.url if guild.icon else "")
        embed.add_field(name="Server ID", value=guild.id, inline=True)
        embed.add_field(name="Owner", value=guild.owner, inline=True)
        embed.add_field(name="Members", value=guild.member_count, inline=True)
        embed.add_field(name="Channels", value=len(guild.channels), inline=True)
        embed.add_field(name="Roles", value=len(guild.roles), inline=True)
        embed.add_field(name="Boost Level", value=guild.premium_tier, inline=True)
        embed.add_field(
            name="Invites",
            value="\n".join(invite_list) if invite_list else "No invite links available.",
            inline=False,
        )
        embed.set_footer(text=f"Server created on {guild.created_at.strftime('%Y-%m-%d')}")

        await ctx.send(embed=embed)
        
    


async def setup(bot):
    await bot.add_cog(BotInfo(bot))
