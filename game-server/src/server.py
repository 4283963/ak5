import asyncio
import json
import signal
import sys
from aiohttp import web
import redis.asyncio as redis

from config import (
    REDIS_HOST,
    REDIS_PORT,
    REDIS_PASSWORD,
    TICK_RATE,
    CHANNEL_COMMANDS,
    CHANNEL_EVENTS,
)
from game_state import GameState
from commands import CommandHandler


class GameServer:
    def __init__(self):
        self.game_state = GameState()
        self.command_handler = CommandHandler(self.game_state)
        self.redis = None
        self.pubsub = None
        self.running = True
        self.tick_interval = 1.0 / TICK_RATE

    async def init(self):
        await self.game_state.init_redis()
        
        self.redis = redis.Redis(
            host=REDIS_HOST,
            port=REDIS_PORT,
            password=REDIS_PASSWORD,
            decode_responses=True
        )
        
        self.pubsub = self.redis.pubsub()
        await self.pubsub.subscribe(CHANNEL_COMMANDS)
        
        print('==================================================')
        print('  复古MUD游戏逻辑服务已启动')
        print(f'  Redis: {REDIS_HOST}:{REDIS_PORT}')
        print(f'  Tick Rate: {TICK_RATE}/s')
        print('==================================================')

    async def handle_command(self, message):
        try:
            data = json.loads(message['data'])
            msg_type = data.get('type')

            if msg_type == 'login':
                await self.game_state.add_player(
                    player_id=data['playerId'],
                    username=data['username']
                )
            elif msg_type == 'logout':
                await self.game_state.remove_player(player_id=data['playerId'])
            elif msg_type == 'command':
                await self.command_handler.handle(
                    player_id=data['playerId'],
                    command=data['command'],
                    args=data.get('args', []),
                    raw=data.get('raw', '')
                )
        except Exception as e:
            print(f'[Error] Failed to handle command: {e}')
            import traceback
            traceback.print_exc()

    async def command_listener(self):
        try:
            async for message in self.pubsub.listen():
                if message['type'] == 'message':
                    await self.handle_command(message)
        except Exception as e:
            print(f'[Error] Command listener error: {e}')
            if self.running:
                await asyncio.sleep(1)
                asyncio.create_task(self.command_listener())

    async def game_tick(self):
        while self.running:
            try:
                await asyncio.sleep(self.tick_interval)
            except Exception as e:
                print(f'[Error] Game tick error: {e}')

    async def health_check(self, request):
        return web.json_response({
            'status': 'ok',
            'service': 'mud-game-server',
            'players': len(self.game_state.players),
            'timestamp': int(asyncio.get_event_loop().time() * 1000)
        })

    async def start_http_server(self):
        app = web.Application()
        app.router.add_get('/health', self.health_check)
        
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, '0.0.0.0', 8080)
        await site.start()
        print('[HTTP] Health check server running on port 8080')

    async def run(self):
        await self.init()
        await self.start_http_server()
        
        await asyncio.gather(
            self.command_listener(),
            self.game_tick(),
        )

    async def shutdown(self):
        print('\n[Shutdown] Shutting down game server...')
        self.running = False
        
        if self.pubsub:
            await self.pubsub.unsubscribe(CHANNEL_COMMANDS)
        
        if self.redis:
            await self.redis.close()
        
        print('[Shutdown] Game server stopped')


async def main():
    server = GameServer()

    def signal_handler():
        asyncio.create_task(server.shutdown())
        asyncio.get_event_loop().stop()

    for sig in (signal.SIGINT, signal.SIGTERM):
        asyncio.get_event_loop().add_signal_handler(sig, signal_handler)

    try:
        await server.run()
    except Exception as e:
        print(f'[Fatal] {e}')
        sys.exit(1)


if __name__ == '__main__':
    asyncio.run(main())
