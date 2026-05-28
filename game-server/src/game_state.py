import asyncio
import json
import time
from typing import Dict, List, Optional
import redis.asyncio as redis

from config import REDIS_HOST, REDIS_PORT, REDIS_PASSWORD, CHANNEL_EVENTS
from models import Player, Enemy, Room, ITEMS
from world import create_world


class GameState:
    def __init__(self):
        self.players: Dict[str, Player] = {}
        self.rooms: Dict[str, Room] = {}
        self.enemies: Dict[str, Enemy] = {}
        self.rooms, self.enemies = create_world()
        self.redis = None
        self._lock = asyncio.Lock()
        self._enemy_locks: Dict[str, asyncio.Lock] = {
            enemy_id: asyncio.Lock() for enemy_id in self.enemies.keys()
        }

    async def init_redis(self):
        self.redis = redis.Redis(
            host=REDIS_HOST,
            port=REDIS_PORT,
            password=REDIS_PASSWORD,
            decode_responses=True
        )
        await self.redis.ping()
        print('[Redis] Game state connected')

    async def publish_event(self, event: dict):
        event['timestamp'] = int(time.time() * 1000)
        await self.redis.publish(CHANNEL_EVENTS, json.dumps(event))

    async def send_private_message(self, username: str, content: str, message_type: str = 'info'):
        await self.publish_event({
            'type': 'private_message',
            'username': username,
            'content': content,
            'messageType': message_type,
        })

    async def send_room_message(self, room_id: str, content: str, message_type: str = 'info', exclude_username: Optional[str] = None):
        await self.publish_event({
            'type': 'room_broadcast',
            'roomId': room_id,
            'content': content,
            'messageType': message_type,
            'excludeUsername': exclude_username,
        })

    async def broadcast(self, content: str, message_type: str = 'info'):
        await self.publish_event({
            'type': 'broadcast',
            'content': content,
            'messageType': message_type,
        })

    async def send_player_state(self, player: Player):
        await self.publish_event({
            'type': 'player_state',
            'username': player.username,
            'state': player.to_dict(),
        })

    async def send_room_update(self, room_id: str):
        room = self.rooms.get(room_id)
        if not room:
            return

        players_in_room = [p.username for p in self.players.values() if p.room_id == room_id]
        enemies_in_room = [self.enemies[eid].to_dict() for eid in room.enemy_ids if eid in self.enemies and self.enemies[eid].is_alive()]

        for player in self.players.values():
            if player.room_id == room_id:
                await self.publish_event({
                    'type': 'room_update',
                    'roomId': room_id,
                    'data': {
                        **room.to_dict(),
                        'players': players_in_room,
                        'enemies': enemies_in_room,
                    }
                })

    async def add_player(self, player_id: str, username: str) -> Player:
        async with self._lock:
            player = Player(id=player_id, username=username)
            player.add_item('fuhua', 3)
            player.add_item('bingfu', 2)
            player.add_item('heal_potion', 2)
            self.players[player_id] = player
            print(f'[Game] Player joined: {username} ({player_id})')
            
            await self.broadcast(f'{username} 进入了游戏世界！', 'system')
            await self.send_player_state(player)
            await self.send_room_update(player.room_id)
            await self.send_player_room_update(player)
            await self.send_private_message(username, '你来到了迷雾森林的入口。输入 look 查看周围环境，输入 help 查看所有命令。')
            await self.send_private_message(username, '背包里有初始物品：火符x3, 冰符x2, 金创药x2。输入 look bag 查看背包。')
            
            return player

    async def remove_player(self, player_id: str):
        async with self._lock:
            player = self.players.pop(player_id, None)
            if player:
                print(f'[Game] Player left: {player.username} ({player_id})')
                await self.broadcast(f'{player.username} 离开了游戏世界。', 'system')
                await self.send_room_update(player.room_id)

    def get_player_by_username(self, username: str) -> Optional[Player]:
        for player in self.players.values():
            if player.username == username:
                return player
        return None

    def get_players_in_room(self, room_id: str) -> List[Player]:
        return [p for p in self.players.values() if p.room_id == room_id]

    def get_enemies_in_room(self, room_id: str) -> List[Enemy]:
        room = self.rooms.get(room_id)
        if not room:
            return []
        return [self.enemies[eid] for eid in room.enemy_ids if eid in self.enemies and self.enemies[eid].is_alive()]

    async def get_enemy_lock(self, enemy_id: str) -> asyncio.Lock:
        if enemy_id not in self._enemy_locks:
            self._enemy_locks[enemy_id] = asyncio.Lock()
        return self._enemy_locks[enemy_id]

    async def send_player_room_update(self, player: Player):
        await self.publish_event({
            'type': 'player_room_update',
            'username': player.username,
            'roomId': player.room_id,
        })
