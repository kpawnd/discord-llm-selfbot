import json
import discord
from discord.ext import commands


with open("config.json", encoding="utf-8") as f:
    config = json.load(f)


class SelfBot(commands.Bot):
    def __init__(self):
        super().__init__(
            command_prefix=config["prefix"],
            self_bot=True,
            help_command=None,
        )
        self.config = config

    async def setup_hook(self):
        await self.load_extension("cogs.llm")

    async def on_ready(self):
        print(f"Online as {self.user} ({self.user.id})")


bot = SelfBot()
bot.run(config["token"])
