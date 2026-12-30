# cogs/movestats.py
import json
from pathlib import Path
from typing import Optional, Dict
import discord
from discord.ext import commands

# --- CONFIG ---
STATS_FILES = {
    "stats": Path("cogs/json/stats.json"),
    "stats2": Path("cogs/json/stats2.json"),
    "stats3": Path("cogs/json/stats3.json"),
    "stats4": Path("cogs/json/stats4.json"),
    "stats5": Path("cogs/json/stats5.json"),
    "stats6": Path("cogs/json/stats6.json"),
}
VIEW_TIMEOUT = 120  # seconds for the interactive view
# ----------------

def safe_load(path: Path) -> Dict:
    if not path.exists():
        return {}
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f) or {}
    except Exception:
        return {}

def safe_write(path: Path, data: Dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

class SourceSelectView(discord.ui.View):
    def __init__(self, author_id: int, guild_id: Optional[int]):
        super().__init__(timeout=VIEW_TIMEOUT)
        self.author_id = author_id
        self.guild_id = guild_id
        self.selected: Optional[str] = None

        # create a button for each stats file
        for name in STATS_FILES.keys():
            self.add_item(SourceButton(name, guild_id))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.author_id

class SourceButton(discord.ui.Button):
    def __init__(self, name: str, guild_id: Optional[int]):
        super().__init__(label=name, style=discord.ButtonStyle.primary, custom_id=f"src_{name}")
        self.name = name
        self.guild_id = guild_id

    async def callback(self, interaction: discord.Interaction):
        view: SourceSelectView = self.view  # type: ignore
        view.selected = self.name
        # acknowledge and show next step (destination selection), pass guild_id forward
        await interaction.response.edit_message(
            content=f"Selected source: **{self.name}**\nNow choose **destination**:",
            embed=None,
            view=DestinationSelectView(interaction.user.id, self.name, self.guild_id)
        )

class DestinationSelectView(discord.ui.View):
    def __init__(self, author_id: int, source_name: str, guild_id: Optional[int]):
        super().__init__(timeout=VIEW_TIMEOUT)
        self.author_id = author_id
        self.source_name = source_name
        self.guild_id = guild_id
        self.selected: Optional[str] = None

        for name in STATS_FILES.keys():
            if name == source_name:
                continue
            self.add_item(DestinationButton(name, guild_id))

        # Add a cancel button
        self.add_item(CancelButton())

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.author_id

class DestinationButton(discord.ui.Button):
    def __init__(self, name: str, guild_id: Optional[int]):
        super().__init__(label=name, style=discord.ButtonStyle.secondary, custom_id=f"dst_{name}")
        self.name = name
        self.guild_id = guild_id

    async def callback(self, interaction: discord.Interaction):
        view: DestinationSelectView = self.view  # type: ignore
        view.selected = self.name
        # proceed to confirm step (copy or move) and pass guild_id
        await interaction.response.edit_message(
            content=(f"Source: **{view.source_name}** → Destination: **{self.name}**\n"
                     "Choose whether to **Copy** (keep source) or **Move** (delete source guild-data after transfer):"),
            embed=None,
            view=ConfirmMoveView(interaction.user.id, view.source_name, self.name, self.guild_id)
        )

class ConfirmMoveView(discord.ui.View):
    def __init__(self, author_id: int, source_name: str, dest_name: str, guild_id: Optional[int]):
        super().__init__(timeout=VIEW_TIMEOUT)
        self.author_id = author_id
        self.source_name = source_name
        self.dest_name = dest_name
        self.guild_id = guild_id

        self.add_item(CopyButton(source_name, dest_name, guild_id))
        self.add_item(MoveButton(source_name, dest_name, guild_id))
        self.add_item(CancelButton())

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.author_id

class CopyButton(discord.ui.Button):
    def __init__(self, src: str, dst: str, guild_id: Optional[int]):
        super().__init__(label="Confirm Copy", style=discord.ButtonStyle.success, custom_id=f"copy_{src}_to_{dst}")
        self.src = src
        self.dst = dst
        self.guild_id = guild_id

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer(thinking=True)
        result_embed = await perform_transfer(self.src, self.dst, do_move=False, guild_id=self.guild_id)
        # disable buttons after action
        for item in self.view.children:
            item.disabled = True
        await interaction.followup.send(embed=result_embed, ephemeral=False)
        try:
            await interaction.message.edit(view=self.view)
        except Exception:
            pass

class MoveButton(discord.ui.Button):
    def __init__(self, src: str, dst: str, guild_id: Optional[int]):
        super().__init__(label="Confirm Move (delete source guild data)", style=discord.ButtonStyle.danger, custom_id=f"move_{src}_to_{dst}")
        self.src = src
        self.dst = dst
        self.guild_id = guild_id

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer(thinking=True)
        result_embed = await perform_transfer(self.src, self.dst, do_move=True, guild_id=self.guild_id)
        for item in self.view.children:
            item.disabled = True
        await interaction.followup.send(embed=result_embed, ephemeral=False)
        try:
            await interaction.message.edit(view=self.view)
        except Exception:
            pass

class CancelButton(discord.ui.Button):
    def __init__(self):
        super().__init__(label="Cancel", style=discord.ButtonStyle.secondary, custom_id="movestats_cancel")

    async def callback(self, interaction: discord.Interaction):
        try:
            # disable all buttons
            for item in self.view.children:
                item.disabled = True
            await interaction.response.edit_message(content="Operation cancelled.", view=self.view, embed=None)
        except Exception:
            await interaction.response.send_message("Cancelled.", ephemeral=True)

async def perform_transfer(src_name: str, dst_name: str, do_move: bool, guild_id: Optional[int] = None) -> discord.Embed:
    """
    Read source and destination files, merge only the entry for the given guild_id.
    If guild_id is None, the function will return an error embed.
    If do_move is True, remove that guild's entry from the source file after merging.
    Returns an embed summarizing the operation.
    """
    if guild_id is None:
        return discord.Embed(title="❌ Error", description="This command must be run from inside a server (no guild detected).", color=discord.Color.red())

    src_path = STATS_FILES.get(src_name)
    dst_path = STATS_FILES.get(dst_name)
    if src_path is None or dst_path is None:
        return discord.Embed(title="❌ Error", description="Invalid source or destination.", color=discord.Color.red())

    # load files
    src_data = safe_load(src_path)
    dst_data = safe_load(dst_path)

    guild_key = str(guild_id)

    src_guild_data = src_data.get(guild_key, {}) if isinstance(src_data, dict) else {}
    dst_guild_data = dst_data.get(guild_key, {}) if isinstance(dst_data, dict) else {}

    src_records = len(src_guild_data) if isinstance(src_guild_data, dict) else 0
    dst_before = len(dst_guild_data) if isinstance(dst_guild_data, dict) else 0

    if src_records == 0:
        return discord.Embed(
            title="ℹ️ Nothing to transfer",
            description=f"No records found in **{src_name}** for this server (guild id `{guild_key}`).",
            color=discord.Color.orange()
        )

    # Merge: overwrite destination entries with source ones for same guild+user
    merged = 0
    if not isinstance(dst_guild_data, dict):
        dst_guild_data = {}
    for user_id, stats in (src_guild_data.items() if isinstance(src_guild_data, dict) else []):
        dst_guild_data[user_id] = stats
        merged += 1

    # write back destination guild data
    dst_data[guild_key] = dst_guild_data
    safe_write(dst_path, dst_data)

    dst_after = len(dst_guild_data)

    src_removed = False
    if do_move:
        # remove the guild entry from source and save source file (or delete if now empty)
        if isinstance(src_data, dict) and guild_key in src_data:
            try:
                del src_data[guild_key]
                # if file becomes empty, delete file, else write updated file
                if src_data:
                    safe_write(src_path, src_data)
                else:
                    try:
                        src_path.unlink(missing_ok=True)
                        src_removed = True
                    except Exception:
                        # couldn't delete file, but was emptied: write empty dict
                        safe_write(src_path, {})
                        src_removed = False
                # if deletion successful above when src_data empty, src_removed already True
                if not src_removed:
                    # verify if guild_key removed and file exists; set flag True if guild_key no longer present
                    src_removed = guild_key not in safe_load(src_path)
            except Exception:
                src_removed = False

    # Build result embed
    desc_lines = [
        f"**{src_name}** → **{dst_name}** (for this server only)",
        "",
        f"📥 Records in source before (this server): `{src_records}`",
        f"📂 Records in destination before (this server): `{dst_before}`",
        f"🔁 Records merged from source into destination: `{merged}`",
        f"📦 Records in destination now (this server): `{dst_after}`",
        ""
    ]
    if do_move:
        desc_lines.append(f"🗑️ Source guild-data removed from `{src_name}`: `{src_removed}`")
    else:
        desc_lines.append("📌 Source preserved (copy performed).")

    embed = discord.Embed(title="✅ Migration Result (server-limited)", description="\n".join(desc_lines), color=discord.Color.green())
    return embed

class MoveStats(commands.Cog):
    """Interactive mover for stats JSON files (guild-limited)."""

    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="movestats")
    @commands.has_permissions(administrator=True)
    async def movestats(self, ctx: commands.Context):
        """
        Start an interactive flow to move/copy between stats files (stats -> stats2 ... stats6).
        This will move/copy data *only for the guild where the command is run*.
        Only administrators may run it.
        """
        if ctx.guild is None:
            await ctx.send("❌ This command must be run from inside a server (not in DMs).")
            return

        author = ctx.author
        guild_id = ctx.guild.id
        # Intro embed
        embed = discord.Embed(
            title="Move / Copy Stats (server-specific)",
            description=(
                "Choose the **source** stats file (where data will come from). "
                "Only records for **this server** will be moved/copied. "
                "After selecting source you'll pick the destination. "
                "Finally choose **Copy** (keep source) or **Move** (delete source server-data after transfer)."
            ),
            color=discord.Color.blue()
        )
        embed.set_footer(text="You have 2 minutes to complete this interaction.")
        view = SourceSelectView(author.id, guild_id)
        await ctx.send(embed=embed, view=view)

    @movestats.error
    async def on_error(self, ctx, error):
        if isinstance(error, commands.MissingPermissions):
            await ctx.send("❌ You need Administrator permissions to use this command.")
        else:
            await ctx.send(f"⚠️ Error: `{error}`")

async def setup(bot):
    await bot.add_cog(MoveStats(bot))
