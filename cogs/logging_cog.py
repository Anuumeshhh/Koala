# cogs/logging_cog.py
import discord
from discord.ext import commands
import json
from pathlib import Path
import datetime
import traceback
import asyncio
from typing import Optional

# ---------------- CONFIG ----------------
LOG_GUILD_ID = 1306249820536832081      # <-- replace with your management server (int)
LOG_CHANNEL_ID = 1424393944858361898    # <-- replace with your management channel (int)
LOG_JSON = Path("cogs/json/command_logs.json")
LOG_PLAIN = Path("cogs/json/command_logs.txt")

# Controls what gets posted to the management channel:
# "all" - every command + errors
# "errors_only" - only command errors
# "admins_only" - only commands invoked by server admins (or IDs in ADMIN_USER_IDS)
# "minimal" - ultra-compact single-line posts
LOG_FILTER = "all"

ADMIN_USER_IDS = {111111111111111111, 222222222222222222}  # optional explicit admin IDs

# Mapping of command name -> emoji
COMMAND_EMOJI = {
    "stats": "📊",
    "stats2": "📊",
    "compare": "⚖️",
    "ban": "🔨",
    "kick": "👢",
}
DEFAULT_EMOJI = "⚙️"
# ----------------------------------------

LOG_JSON.parent.mkdir(parents=True, exist_ok=True)

class LogCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        if not LOG_JSON.exists():
            LOG_JSON.write_text("[]", encoding="utf-8")

    def _append_json(self, entry: dict):
        try:
            data = json.loads(LOG_JSON.read_text(encoding="utf-8"))
        except Exception:
            data = []
        data.append(entry)
        LOG_JSON.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")

    def _append_plain(self, text: str):
        try:
            with LOG_PLAIN.open("a", encoding="utf-8") as f:
                f.write(text + "\n")
        except Exception as e:
            print("Failed writing plain log:", e)

    def _emoji_for(self, command_name: Optional[str]) -> str:
        if not command_name:
            return DEFAULT_EMOJI
        command_name = command_name.lower()
        if command_name in COMMAND_EMOJI:
            return COMMAND_EMOJI[command_name]
        for k, v in COMMAND_EMOJI.items():
            if command_name.startswith(k):
                return v
        return DEFAULT_EMOJI

    def _should_post_to_channel(self, entry: dict) -> bool:
        if LOG_FILTER == "all":
            return True
        if LOG_FILTER == "minimal":
            return True
        if LOG_FILTER == "errors_only":
            return entry.get("context", "").endswith("error")
        if LOG_FILTER == "admins_only":
            return entry.get("user_id") in ADMIN_USER_IDS
        return True

    def _mention_to_display(self, raw: str, mentions: list) -> str:
        """
        Convert any <@...> mentions in raw to @display_name using the mentions list
        (mentions is a list of Member objects from discord.Message.mentions).
        """
        if not mentions or not raw:
            return raw
        out = raw
        for member in mentions:
            try:
                # both <@id> and <@!id> forms
                out = out.replace(member.mention, f"@{member.display_name}")
            except Exception:
                continue
        return out

    def _extract_command_text_from_message(self, message: discord.Message) -> str:
        """
        Convert a message like "+stats2 @user" into a readable string:
        "stats2 @alpha" (mention replaced with display name).
        If message is missing, fall back to just the command name.
        """
        if not message or not message.content:
            return ""
        raw = message.content.strip()
        tokens = raw.split()
        if not tokens:
            return raw
        first = tokens[0]
        # remove a single leading prefix character if it's a common prefix
        if first and first[0] in ("!", "+", "?", "."):
            cmd_token = first.lstrip("!+?.")
        else:
            cmd_token = first
        args_part = " ".join(tokens[1:]) if len(tokens) > 1 else ""
        args_part = self._mention_to_display(args_part, getattr(message, "mentions", []))
        if args_part:
            return f"{cmd_token} {args_part}"
        return cmd_token

    async def _post_simple_log(self, entry: dict):
        """
        Simplified log message with clickable channel and message link:
        📊 user#1234 (ID: 1234) — Cmd: stats2 @alpha
        Server: Normie's server (1104...) — Channel: #general — [Jump to Message]
        """
        if not self._should_post_to_channel(entry):
            return

        mgmt_guild = self.bot.get_guild(LOG_GUILD_ID)
        if not mgmt_guild:
            return
        log_channel = mgmt_guild.get_channel(LOG_CHANNEL_ID)
        if not log_channel:
            return

        # Admin filter check per-guild (if admins_only)
        if LOG_FILTER == "admins_only" and entry.get("guild_id"):
            try:
                guild = self.bot.get_guild(entry["guild_id"])
                if guild:
                    member = guild.get_member(entry["user_id"])
                    if member and not (member.guild_permissions.administrator or member.id in ADMIN_USER_IDS):
                        return
            except Exception:
                pass

        emoji = self._emoji_for(entry.get("command_name"))
        user_name = entry.get("user_name", "-")
        user_id = entry.get("user_id", "-")
        command_text = entry.get("command_text") or entry.get("command_name") or "-"
        guild_name = entry.get("guild_name") or "DM"
        guild_id = entry.get("guild_id") or "-"

        # Try to make clickable #channel mention if possible
        channel_name = entry.get("channel_name") or "DM"
        channel_id = entry.get("channel_id")

        channel_mention = f"<#{channel_id}>" if channel_id and channel_id != "-" else "DM"

        # Optional message jump URL (Discord's "Jump to Message" link)
        jump_url = entry.get("message_jump_url")
        jump_part = f"[Jump to Message]({jump_url})" if jump_url else ""

        text = (
            f"{emoji} {user_name} (ID: {user_id})\nCmd: {command_text}\n"
            f"Server: {guild_name} ({guild_id})'\nChannel: {channel_mention} {jump_part}"
        )

        try:
            await log_channel.send(text)
        except Exception as e:
            print("Failed to send simple log:", e)

    # ---------- Event listeners ----------
    @commands.Cog.listener()
    async def on_command(self, ctx: commands.Context):
        try:
            user = ctx.author
            guild = ctx.guild
            timestamp = datetime.datetime.datetime.utcnow().isoformat() if False else datetime.datetime.utcnow().isoformat()
            # Build readable command text from message (converts mentions to @display_name)
            command_text = self._extract_command_text_from_message(getattr(ctx, "message", None))

            entry = {
                "timestamp": timestamp,
                "user_name": f"{user.name}#{user.discriminator}",
                "user_id": user.id,
                "command_name": ctx.command.qualified_name if ctx.command else "unknown",
                "command_text": command_text,
                "args": None,
                "guild_name": guild.name if guild else None,
                "guild_id": guild.id if guild else None,
                "channel_name": getattr(ctx.channel, "name", str(ctx.channel)),
                "channel_id": ctx.channel.id if ctx.channel else None,
                "message_id": ctx.message.id if getattr(ctx, "message", None) else None,
                "message_jump_url": getattr(ctx.message, "jump_url", None),
                "context": "prefix_command"
            }

            # persist locally
            self._append_json(entry)
            plain = f"{entry['user_name']} ({entry['user_id']}) ran {entry['command_text']} in {entry.get('guild_name','DM')} ({entry.get('guild_id')})"
            self._append_plain(plain)

            # send to management channel (non-blocking)
            asyncio.create_task(self._post_simple_log(entry))
        except Exception:
            print("Error in on_command log:")
            traceback.print_exc()

    @commands.Cog.listener()
    async def on_command_error(self, ctx: commands.Context, error: Exception):
        try:
            user = ctx.author
            guild = ctx.guild
            timestamp = datetime.datetime.utcnow().isoformat()
            command_text = self._extract_command_text_from_message(getattr(ctx, "message", None))

            entry = {
                "timestamp": timestamp,
                "user_name": f"{user.name}#{user.discriminator}",
                "user_id": user.id,
                "command_name": ctx.command.qualified_name if ctx.command else "unknown",
                "command_text": command_text,
                "error": repr(error),
                "guild_name": guild.name if guild else None,
                "guild_id": guild.id if guild else None,
                "channel_name": getattr(ctx.channel, "name", str(ctx.channel)),
                "channel_id": ctx.channel.id if ctx.channel else None,
                "message_id": ctx.message.id if getattr(ctx, "message", None) else None,
                "message_jump_url": getattr(ctx.message, "jump_url", None),
                "context": "prefix_command_error"
            }

            self._append_json(entry)
            plain = f"ERROR {entry['user_name']} ({entry['user_id']}) {entry['command_text']} -> {entry['error']}"
            self._append_plain(plain)
            asyncio.create_task(self._post_simple_log(entry))
        except Exception:
            traceback.print_exc()

    @commands.Cog.listener()
    async def on_interaction(self, interaction: discord.Interaction):
        try:
            if interaction.type.name != "application_command":
                return
            user = interaction.user
            guild = interaction.guild
            timestamp = datetime.datetime.utcnow().isoformat()

            # Flatten options into a readable string and replace mentions where possible
            options = []
            if interaction.data and "options" in interaction.data:
                def flatten_opts(opts):
                    for o in opts:
                        if "value" in o:
                            options.append(f"{o.get('name')}={o.get('value')}")
                        if "options" in o:
                            flatten_opts(o["options"])
                flatten_opts(interaction.data["options"])
            args_text = ", ".join(options) if options else ""

            # Build a slash-like command_text, e.g. "stats arg1=val"
            cmd_name = interaction.data.get("name") if interaction.data else "application_command"
            command_text = f"{cmd_name} {args_text}".strip()

            entry = {
                "timestamp": timestamp,
                "user_name": f"{user.name}#{user.discriminator}",
                "user_id": user.id,
                "command_name": cmd_name,
                "command_text": command_text,
                "args": args_text,
                "guild_name": guild.name if guild else None,
                "guild_id": guild.id if guild else None,
                "channel_name": getattr(interaction.channel, "name", str(interaction.channel)),
                "channel_id": interaction.channel.id if interaction.channel else None,
                "message_id": None,
                "message_jump_url": None,
                "context": "slash_command"
            }
            self._append_json(entry)
            plain = f"{entry['user_name']} ({entry['user_id']}) used /{entry['command_text']} in {entry.get('guild_name','DM')}"
            self._append_plain(plain)
            asyncio.create_task(self._post_simple_log(entry))
        except Exception:
            traceback.print_exc()

async def setup(bot: commands.Bot):
    await bot.add_cog(LogCog(bot))
