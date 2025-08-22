import disnake
from disnake.ext import commands, tasks
import random
import sys
from disnake.gateway import DiscordWebSocket

class Changetomobileicon(DiscordWebSocket):
    async def identify(self):
        payload = {
            'op': self.IDENTIFY,
            'd': {
                'token': self.token,
                'properties': {
                    '$os': sys.platform,
                    '$browser': 'Discord Android',
                    '$device': 'Discord Android',
                    '$referrer': '',
                    '$referring_domain': ''
                },
                'compress': True,
                'large_threshold': 250,
                'v': 3
            }
        }
        if self.shard_id is not None and self.shard_count is not None:
            payload['d']['shard'] = [self.shard_id, self.shard_count]
        state = self._connection
        if state._activity is not None or state._status is not None:
            payload['d']['presence'] = {
                'status': state._status,
                'game': state._activity,
                'since': 0,
                'afk': False
            }
        if state._intents is not None:
            payload['d']['intents'] = state._intents.value
        await self.call_hooks('before_identify', self.shard_id, initial=self._initial_identify)
        await self.send_as_json(payload)

DiscordWebSocket.identify = Changetomobileicon.identify

ACTIVITIES = [
    {"name": "Cevil Squad", "type": disnake.ActivityType.watching},
    {"name": "Cevil Squad", "type": disnake.ActivityType.playing},
    {"name": "Cevil Squad", "type": disnake.ActivityType.listening},
    {"name": "Cevil Squad", "type": disnake.ActivityType.streaming},
    {"name": "Cevil Squad", "type": disnake.ActivityType.competing}
]

class StatusUpdater(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.update_status.start()

    def cog_unload(self):
        self.update_status.cancel()

    @tasks.loop(seconds=5.0)
    async def update_status(self):
        activity_data = random.choice(ACTIVITIES)
        activity = disnake.Activity(
            name=activity_data["name"],
            type=activity_data["type"]
        )
        await self.bot.change_presence(activity=activity)

    @update_status.before_loop
    async def before_update_status(self):
        await self.bot.wait_until_ready()

def setup(bot):
    bot.add_cog(StatusUpdater(bot))