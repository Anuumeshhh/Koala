import discord
from discord.ext import commands

class ModMail(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.modmail_guild_id = 1265342884186423327  # Replace with your server ID
        self.active_channels = {}  # Store user-channel mappings
        self.modmail_category_id = None  # Store the category ID

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot:
            return  # Ignore bot messages

        # Ignore messages in guilds to avoid interfering with commands
        if message.guild is not None:
            return

        guild = self.bot.get_guild(self.modmail_guild_id)
        if not guild:
            return

        category = guild.get_channel(self.modmail_category_id) if self.modmail_category_id else None

        # Check if a channel already exists for the user
        if message.author.id in self.active_channels:
            channel = guild.get_channel(self.active_channels[message.author.id])
        else:
            # Create a new channel for the user in the specified category
            overwrites = {
                guild.default_role: discord.PermissionOverwrite(read_messages=False),
                guild.me: discord.PermissionOverwrite(read_messages=True)
            }
            channel = await guild.create_text_channel(name=f"{message.author.name}-{message.author.id}", overwrites=overwrites, category=category)
            self.active_channels[message.author.id] = channel.id
            await channel.send("@everyone New modmail received!")


        # Send the message content directly (no embeds)
        await channel.send(f"{message.author}: {message.content}")

        if message.attachments:
            for attachment in message.attachments:
                file = await attachment.to_file()
                await channel.send(file=file)

    @commands.command()
    @commands.has_permissions(manage_messages=True)
    async def setcategory(self, ctx, category_id: int):
        """
        Set the category where modmail channels will be created.
        Usage: !setcategory <category_id>
        """
        category = ctx.guild.get_channel(category_id)
        if isinstance(category, discord.CategoryChannel):
            self.modmail_category_id = category_id
            await ctx.send(f"Modmail category set to: {category.name}")
        else:
            await ctx.send("Invalid category ID. Please provide a valid category.")

    @commands.command()
    @commands.has_permissions(manage_messages=True)
    async def reply(self, ctx, *, response: str):
        """
        Staff can reply to a user by simply typing the message in the appropriate channel.
        Usage: !reply Your message here
        """
        if ctx.channel.id not in self.active_channels.values():
            await ctx.send("This command can only be used in a modmail channel.")
            return

        # Get the user_id from the channel name
        try:
            user_id = int(ctx.channel.name.split('-')[-1])
        except ValueError:
            await ctx.send("Invalid channel format.")
            return

        user = self.bot.get_user(user_id)

        if user:
            try:
                await user.send(response)
                await ctx.send(f"Reply sent to {user.name}.")

                # Forward attachments if available
                if ctx.message.attachments:
                    for attachment in ctx.message.attachments:
                        file = await attachment.to_file()
                        await user.send(file=file)

            except discord.Forbidden:
                await ctx.send("Failed to send the message. The user may have DMs disabled.")
        else:
            await ctx.send("User not found or offline.")

    @commands.command()
    @commands.has_permissions(manage_messages=True)
    async def close(self, ctx):
        """
        Close the modmail channel and delete it.
        Usage: !close
        """
        if ctx.channel.id not in self.active_channels.values():
            await ctx.send("This command can only be used in a modmail channel.")
            return

        try:
            user_id = int(ctx.channel.name.split('-')[-1])
        except ValueError:
            await ctx.send("Invalid channel format.")
            return

        del self.active_channels[user_id]

        await ctx.send("Closing this channel...")
        await ctx.channel.delete()

    @commands.command()
    @commands.has_permissions(manage_messages=True)
    async def dm(self, ctx, user_id: int, *, message: str):
        user = self.bot.get_user(user_id)
        if user:
            try:
                await user.send(message)
                await ctx.send(f"Message successfully sent to {user.name}.")
            except discord.Forbidden:
                await ctx.send("Failed to send the message. The user may have DMs disabled.")
        else:
            await ctx.send("User not found or offline.")



async def setup(bot: commands.Bot):
    await bot.add_cog(ModMail(bot))
