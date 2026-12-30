# File: cogs/cog_manager.py
import discord
from discord.ext import commands
import traceback
import pkgutil
import importlib
from pathlib import Path
from typing import List

# Owner-like extra allowed user
ALLOWED_USER_ID = 778857075409158184

def is_owner_or_allowed():
    async def predicate(ctx):
        # builtin owner check
        try:
            if await ctx.bot.is_owner(ctx.author):
                return True
        except Exception:
            pass
        # allow the specific user id
        if ctx.author.id == ALLOWED_USER_ID:
            return True
        return False
    return commands.check(predicate)


class CogManager(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.cogs_root = Path("cogs")

    def _discover_subpackages(self) -> List[str]:
        """
        Return list of subpackage names under 'cogs' (only directories containing __init__.py).
        Example: if cogs/stats_files exists, returns ['stats_files'].
        """
        out = []
        if not self.cogs_root.exists():
            return out
        for p in sorted(self.cogs_root.iterdir()):
            if p.is_dir() and (p / "__init__.py").exists():
                out.append(p.name)
        return out

    def _possible_paths(self, name: str):
        """
        Build prioritized list of module import paths to try for a short name.
        Examples:
         - 'stats5' -> cogs.stats5, cogs.<each_subpkg>.stats5, stats_files.stats5, stats5 (raw)
         - 'foo.bar' -> 'foo.bar' (try as-is) then also try cogs.foo.bar etc.
        """
        candidates = []
        subpkgs = self._discover_subpackages()

        # if user supplied a dotted path, try it first
        if "." in name:
            candidates.append(name)

            # also try to prefix with 'cogs.' if it's a relative module inside cogs
            if not name.startswith("cogs."):
                candidates.append(f"cogs.{name}")

        else:
            # plain short name: try common locations
            candidates.append(f"cogs.{name}")
            # try every discovered subpackage under cogs (cogs.<subpkg>.<name>)
            for sub in subpkgs:
                candidates.append(f"cogs.{sub}.{name}")
            # try top-level package names that sometimes used
            candidates.extend([
                f"stats_files.{name}",
                f"embed_files.{name}",
                f"add_stats.{name}",
                name,  # raw name last
            ])

        # deduplicate preserving order
        seen = set()
        return [p for p in candidates if not (p in seen or seen.add(p))]

    async def _try_load(self, path: str):
        try:
            await self.bot.load_extension(path)
            return True, None
        except Exception:
            tb = traceback.format_exc()
            return False, tb

    async def _try_unload(self, path: str):
        try:
            await self.bot.unload_extension(path)
            return True, None
        except Exception:
            tb = traceback.format_exc()
            return False, tb

    # -- commands ---------------------------------------------------------
    @commands.command(name='load')
    @is_owner_or_allowed()
    async def load_cog(self, ctx, *, cog: str):
        """Load a cog. Supports short name (stats5) or dotted path."""
        tried = []
        for path in self._possible_paths(cog):
            success, tb = await self._try_load(path)
            tried.append((path, success, tb))
            if success:
                await ctx.send(f"✅ Loaded `{path}`")
                return

        # failed all attempts - show helpful message & last traceback to console
        msg = "❌ Failed to load cog. Tried the following paths:\n"
        for path, success, tb in tried:
            msg += f"- `{path}`: {'OK' if success else 'ERROR'}\n"
        await ctx.send(msg)
        print("Failed to load cog. Detailed traceback (last attempt):")
        print(tried[-1][2])

    @commands.command(name='unload')
    @is_owner_or_allowed()
    async def unload_cog(self, ctx, *, cog: str):
        """Unload a cog. Accepts short or dotted names."""
        tried = []
        for path in self._possible_paths(cog):
            success, tb = await self._try_unload(path)
            tried.append((path, success, tb))
            if success:
                await ctx.send(f"✅ Unloaded `{path}`")
                return

        msg = "❌ Failed to unload cog. Tried the following paths:\n"
        for path, success, tb in tried:
            msg += f"- `{path}`: {'OK' if success else 'ERROR'}\n"
        await ctx.send(msg)
        print("Failed to unload cog. Detailed traceback (last attempt):")
        print(tried[-1][2])

    @commands.command(name='reload')
    @is_owner_or_allowed()
    async def reload_cog(self, ctx, *, cog: str):
        """Reload a cog (tries sensible paths)."""
        tried = []
        for path in self._possible_paths(cog):
            # attempt unload (ignore errors) then load
            await self._try_unload(path)
            success, tb = await self._try_load(path)
            tried.append((path, success, tb))
            if success:
                await ctx.send(f"🔁 Reloaded `{path}`")
                return

        msg = "❌ Failed to reload cog. Tried the following paths:\n"
        for path, success, tb in tried:
            msg += f"- `{path}`: {'OK' if success else 'ERROR'}\n"
        await ctx.send(msg)
        print("Failed to reload cog. Detailed traceback (last attempt):")
        print(tried[-1][2])

    # Optional utility to auto-load all cogs under the cogs package (call from startup)
    async def load_all_cogs(self, base_package="cogs"):
        """Auto-load all immediate submodules in the cogs package (non-recursive)."""
        try:
            pkg = importlib.import_module(base_package)
        except Exception:
            print(f"Could not import package: {base_package}")
            return

        pkgpath = Path(pkg.__file__).parent
        for finder, name, ispkg in pkgutil.iter_modules([str(pkgpath)]):
            path = f"{base_package}.{name}"
            try:
                await self.bot.load_extension(path)
                print(f"Auto-loaded {path}")
            except Exception:
                print(f"Auto-load failed for {path}:")
                traceback.print_exc()

async def setup(bot):
    await bot.add_cog(CogManager(bot))
