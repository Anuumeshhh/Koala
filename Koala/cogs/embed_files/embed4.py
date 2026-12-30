import discord 
from discord.ext import commands
import json
from typing import Union
from pathlib import Path


EMBED_IMAGES_FILE = Path("cogs/json/embed_images4.json")


class Embed4Cog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.embed_images = self.load_json(EMBED_IMAGES_FILE)
        # List of background image paths

    def load_json(self, file_path: Path):
        """
        Load JSON data from a file. Return an empty dict if the file doesn't exist or fails to load.
        """
        if file_path.exists():
            try:
                with file_path.open("r", encoding="utf-8") as file:
                    return json.load(file)
            except (json.JSONDecodeError, OSError) as e:
                print(f"Error loading {file_path}: {e}")
        return {}

    def save_json(self, file_path: Path, data: dict):
        """
        Save JSON data to a file. Create parent directories if needed.
        """
        try:
            file_path.parent.mkdir(parents=True, exist_ok=True)
            with file_path.open("w", encoding="utf-8") as file:
                json.dump(data, file, indent=4)
        except OSError as e:
            print(f"Error saving {file_path}: {e}")


    def save_images(self):
        with open(EMBED_IMAGES_FILE, "w") as f:
            json.dump(self.embed_images, f, indent=4)

# -----------------------EMBED SET IMAGE IN STATS-------------------------------------
    
    @commands.command(name="embed_set_image4",  aliases=["esi4"])
    @commands.has_permissions(administrator=True)
    async def embed_set_image(self, ctx, link: str):
        """
        Set the image URL for stats embeds in the current server.
        """
        guild_id = str(ctx.guild.id)
        self.embed_images.setdefault(guild_id, {})["image"] = link
        self.save_images()
        await ctx.send("✅ Embed image has been set successfully!")
    
    @commands.command(name="embed_set_thumbnail4", aliases=["est4"])
    @commands.has_permissions(administrator=True)
    async def embed_set_thumbnail(self, ctx, link: str):
        """
        Set the thumbnail URL for stats embeds in the current server.
        """
        guild_id = str(ctx.guild.id)
        self.embed_images.setdefault(guild_id, {})["thumbnail"] = link
        self.save_images()
        await ctx.send("✅ Embed thumbnail has been set successfully!")

    @commands.command(name="embed_delete_image4", aliases=["edi4"])
    @commands.has_permissions(administrator=True)
    async def embed_delete_image(self, ctx):
        """
        Delete the embed image for the current server.
        """
        guild_id = str(ctx.guild.id)

        if guild_id in self.embed_images and "image" in self.embed_images[guild_id]:
            del self.embed_images[guild_id]["image"]
            self.save_images()
            await ctx.send("✅ Embed image has been deleted successfully!")
        else:
            await ctx.send("❌ No embed image is set for this server.")

    @commands.command(name="embed_delete_thumbnail4", aliases=["edt4"])
    @commands.has_permissions(administrator=True)
    async def embed_delete_thumbnail(self, ctx):
        """
        Delete the embed thumbnail for the current server.
        """
        guild_id = str(ctx.guild.id)

        if guild_id in self.embed_images and "thumbnail" in self.embed_images[guild_id]:
            del self.embed_images[guild_id]["thumbnail"]
            self.save_images()
            await ctx.send("✅ Embed thumbnail has been deleted successfully!")
        else:
            await ctx.send("❌ No embed thumbnail is set for this server.")

async def setup(bot):
    await bot.add_cog(Embed4Cog(bot))
