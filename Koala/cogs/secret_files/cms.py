# file: cogs/stats_handler.py

import re
import json
import uuid
from discord.ext import commands

STATS_FILE = "statsmkc.json"
COMBINE_TEMP_FILE = "combine_temp.json"

class StatsHandler(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.server_stats = self.load_json(STATS_FILE)
        self.combine_temp = self.load_json(COMBINE_TEMP_FILE)

    def load_json(self, path):
        try:
            with open(path, 'r') as f:
                return json.load(f)
        except:
            return {}

    def save_json(self, path, data):
        with open(path, 'w') as f:
            json.dump(data, f, indent=4)

    def _parse_single_player_stats(self, line):
        parts = line.split()
        user_id = parts[0]
        stats = list(map(float, parts[1:]))
        keys = [
            "goals", "assists", "shots_taken", "successful_dribbled",
            "passes", "possession_won", "possession_lost", "fouls",
            "fouls_earned", "saves"
        ]
        return {"user_id": user_id, **dict(zip(keys, stats))}

    @commands.command(name="as_combine")
    @commands.has_permissions(administrator=True)
    async def as_combine(self, ctx):
        if not ctx.message.reference:
            await ctx.send("Reply to a message containing the stats to combine.")
            return

        try:
            replied_message = await ctx.channel.fetch_message(ctx.message.reference.message_id)
        except:
            await ctx.send("❌ Failed to fetch the replied message.")
            return

        code_blocks = re.findall(r"```(?:text\n)?(.*?)```", replied_message.content.strip(), re.DOTALL)
        await ctx.send(f"🔍 Found {len(code_blocks)} code block(s).")

        if not code_blocks:
            await ctx.send("❌ No valid stats found.")
            return

        parsed_stats = []

        def parse_lines(lines):
            return [self._parse_single_player_stats(line.strip())
                    for line in lines if re.match(r'^\d+\s+\d+(?:\.\d+){9}$', line.strip())]

        main_lines = parse_lines(code_blocks[0].split('\n'))
        parsed_stats.extend(main_lines)

        if len(code_blocks) > 1:
            sub_lines = [line[1:].strip() for line in code_blocks[1].split('\n')
                         if line.startswith('*') and re.match(r'^\*\d+\s+\d+(?:\.\d+){9}$', line)]
            sub_parsed = [self._parse_single_player_stats(l) for l in sub_lines]
            parsed_stats.extend(sub_parsed)

        await ctx.send(f"✅ Parsed {len(parsed_stats)} player stat lines.")

        stat_id = str(uuid.uuid4())[:8]
        self.combine_temp[stat_id] = parsed_stats
        self.save_json(COMBINE_TEMP_FILE, self.combine_temp)

        await ctx.send(f"✅ Stats combined and stored with ID: `{stat_id}`")

    @commands.command(name="cm_stats")
    @commands.has_permissions(administrator=True)
    async def cm_stats(self, ctx, *stat_ids):
        guild_id = str(ctx.guild.id)

        if guild_id not in self.server_stats:
            self.server_stats[guild_id] = {}

        combined_players = {}
        keys = [
            "goals", "assists", "shots_taken", "successful_dribbled",
            "passes", "possession_won", "possession_lost", "fouls",
            "fouls_earned", "saves"
        ]

        for stat_id in stat_ids:
            if stat_id not in self.combine_temp:
                await ctx.send(f"⚠️ ID `{stat_id}` not found.")
                return
            for player in self.combine_temp[stat_id]:
                uid = player["user_id"]
                if uid not in combined_players:
                    combined_players[uid] = {"matches": 1, **{k: player[k] for k in keys}}
                else:
                    combined_players[uid]["matches"] += 1
                    for k in keys:
                        combined_players[uid][k] += player[k]

        for uid, data in combined_players.items():
            if uid not in self.server_stats[guild_id]:
                self.server_stats[guild_id][uid] = {"matches": 0, **{k: 0 for k in keys}}
            self.server_stats[guild_id][uid]["matches"] += data["matches"]
            for k in keys:
                self.server_stats[guild_id][uid][k] += data[k]

        self.save_json(STATS_FILE, self.server_stats)
        await ctx.send(f"✅ Combined stats for {len(stat_ids)} IDs saved to server stats.")

async def setup(bot):
    await bot.add_cog(StatsHandler(bot))
