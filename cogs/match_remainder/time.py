# File path: bot/cogs/reminder.py

import discord
from discord.ext import commands, tasks
from discord import app_commands
import json
import datetime
import pytz
from pathlib import Path


# File to store reminders
REMINDER_FILE = Path("cogs/match_remainder/reminders.json")

def load_reminders():
    """Load reminders from a JSON file."""
    try:
        with open(REMINDER_FILE, "r") as file:
            return json.load(file)
    except FileNotFoundError:
        return []

def save_reminders(reminders):
    """Save reminders to a JSON file."""
    with open(REMINDER_FILE, "w") as file:
        json.dump(reminders, file, indent=4)

class ReminderCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.reminders = load_reminders()
        self.check_reminders.start()

    # Slash command to set a reminder
    @app_commands.command(name="settimes", description="Schedule a reminder with roles, time, and a message.")
    @commands.has_permissions(administrator=True)
    async def settime(self, interaction: discord.Interaction, 
                      role1: discord.Role, 
                      role2: discord.Role, 
                      time: str, 
                      message: str):
        """
        Slash command to schedule a reminder.
        """
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
            return
        try:
            # Convert IST time string to datetime
            ist = pytz.timezone("Asia/Kolkata")
            time_obj = datetime.datetime.strptime(time, "%I:%M %p")
            now = datetime.datetime.now(ist)
            schedule_time = now.replace(hour=time_obj.hour, minute=time_obj.minute, second=0, microsecond=0)

            if schedule_time < now:
                schedule_time += datetime.timedelta(days=1)

            reminder = {
                "guild_id": interaction.guild_id,
                "channel_id": interaction.channel_id,
                "role1_id": role1.id,
                "role2_id": role2.id,
                "time": schedule_time.isoformat(),
                "message": message
            }

            self.reminders.append(reminder)
            save_reminders(self.reminders)

            await interaction.response.send_message(f"Reminder set for {schedule_time.strftime('%I:%M %p')} IST.")
        except ValueError:
            await interaction.response.send_message("Invalid time format. Use HH:MM AM/PM (e.g., 08:30 PM).", ephemeral=True)

    # Command to show all reminders
    @commands.command(name="showtime")
    async def showtime(self, ctx):
        """
        Show all scheduled reminders, including the date and channel.
        """
        if not self.reminders:
            await ctx.send("No reminders are set.")
            return

        embed = discord.Embed(title="Scheduled Reminders", color=discord.Color.blue())
        for idx, reminder in enumerate(self.reminders):
            reminder_time = datetime.datetime.fromisoformat(reminder["time"])
            formatted_time = reminder_time.strftime("%I:%M %p, %d %B %Y")  # Format date and time
            channel = self.bot.get_channel(reminder["channel_id"])  # Fetch channel object

            embed.add_field(
                name=f"Reminder #{idx + 1}",
                value=(
                    f"**Time (IST):** {formatted_time}\n"
                    f"**Roles:** <@&{reminder['role1_id']}> and <@&{reminder['role2_id']}>\n"
                    f"**Channel:** {channel.mention if channel else 'Unknown'}\n"
                    f"**Message:** {reminder['message']}"
                ),
                inline=False
            )
        await ctx.send(embed=embed)


    # Command to delete a reminder
    @commands.command(name="delete")
    async def delete(self, ctx, index: int):
        """
        Delete a reminder by index.
        """
        if 0 <= index - 1 < len(self.reminders):
            removed = self.reminders.pop(index - 1)
            save_reminders(self.reminders)
            await ctx.send(f"Deleted reminder: {removed['message']}")
        else:
            await ctx.send("Invalid index. Use +showtimes to view reminders.")

    @tasks.loop(minutes=1)
    async def check_reminders(self):
        """
        Check if any reminder is due and send the message.
        """
        ist = pytz.timezone("Asia/Kolkata")
        now = datetime.datetime.now(ist)
        for reminder in self.reminders[:]:
            reminder_time = datetime.datetime.fromisoformat(reminder["time"])
            if now >= reminder_time:
                channel = self.bot.get_channel(reminder["channel_id"])
                if channel:
                    role1 = f"<@&{reminder['role1_id']}>"
                    role2 = f"<@&{reminder['role2_id']}>"
                    await channel.send(f"{role1} {role2} Reminder: {reminder['message']}")
                self.reminders.remove(reminder)
                save_reminders(self.reminders)

    @check_reminders.before_loop
    async def before_check_reminders(self):
        await self.bot.wait_until_ready()

async def setup(bot):
    await bot.add_cog(ReminderCog(bot))
