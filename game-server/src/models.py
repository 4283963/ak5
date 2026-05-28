import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional
from enum import Enum


class Direction(Enum):
    NORTH = 'north'
    SOUTH = 'south'
    EAST = 'east'
    WEST = 'west'
    UP = 'up'
    DOWN = 'down'


DIRECTION_ALIASES = {
    'n': 'north',
    's': 'south',
    'e': 'east',
    'w': 'west',
    'u': 'up',
    'd': 'down',
}


@dataclass
class Item:
    id: str
    name: str
    type: str
    description: str
    effect: dict = field(default_factory=dict)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'type': self.type,
            'description': self.description,
        }


ITEMS = {
    'fuhua': Item(
        id='fuhua',
        name='火符',
        type='talisman',
        description='一张画着红色符咒的黄纸，据说能召唤火焰。使用后下一次攻击伤害翻倍。',
        effect={'damage_multiplier': 2}
    ),
    'bingfu': Item(
        id='bingfu',
        name='冰符',
        type='talisman',
        description='一张散发着寒气的蓝色符咒，使用后敌人无法反击一回合。',
        effect={'freeze': True}
    ),
    'heal_potion': Item(
        id='heal_potion',
        name='金创药',
        type='consumable',
        description='一瓶红色的药水，能恢复50点生命值。',
        effect={'heal': 50}
    ),
}


@dataclass
class Player:
    id: str
    username: str
    hp: int = 100
    max_hp: int = 100
    attack: int = 10
    defense: int = 5
    room_id: str = 'room_entrance'
    login_time: float = field(default_factory=time.time)
    last_action_time: float = field(default_factory=time.time)
    inventory: Dict[str, int] = field(default_factory=dict)
    active_effects: Dict[str, any] = field(default_factory=dict)

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'hp': self.hp,
            'maxHp': self.max_hp,
            'attack': self.attack,
            'defense': self.defense,
            'room': self.room_id,
            'inventory': self.inventory,
        }

    def add_item(self, item_id: str, quantity: int = 1):
        self.inventory[item_id] = self.inventory.get(item_id, 0) + quantity

    def remove_item(self, item_id: str, quantity: int = 1) -> bool:
        if self.inventory.get(item_id, 0) >= quantity:
            self.inventory[item_id] -= quantity
            if self.inventory[item_id] <= 0:
                del self.inventory[item_id]
            return True
        return False

    def has_item(self, item_id: str) -> bool:
        return self.inventory.get(item_id, 0) > 0

    def take_damage(self, damage: int) -> int:
        actual_damage = max(1, damage - self.defense)
        self.hp = max(0, self.hp - actual_damage)
        return actual_damage

    def is_alive(self) -> bool:
        return self.hp > 0


@dataclass
class Enemy:
    id: str
    name: str
    hp: int
    max_hp: int
    attack: int
    defense: int
    room_id: str
    description: str = ''

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'hp': self.hp,
            'maxHp': self.max_hp,
            'attack': self.attack,
            'defense': self.defense,
            'description': self.description,
        }

    def take_damage(self, damage: int) -> int:
        actual_damage = max(1, damage - self.defense)
        self.hp = max(0, self.hp - actual_damage)
        return actual_damage

    def is_alive(self) -> bool:
        return self.hp > 0


@dataclass
class Room:
    id: str
    name: str
    description: str
    exits: Dict[str, str] = field(default_factory=dict)
    enemy_ids: List[str] = field(default_factory=list)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'exits': list(self.exits.keys()),
        }
