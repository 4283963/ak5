import asyncio
import random
from typing import List
from game_state import GameState
from models import Player, DIRECTION_ALIASES, ITEMS


class CommandHandler:
    def __init__(self, game_state: GameState):
        self.game_state = game_state

    async def handle(self, player_id: str, command: str, args: List[str], raw: str):
        player = self.game_state.players.get(player_id)
        if not player:
            return

        player.last_action_time = __import__('time').time()

        cmd = command.lower()

        handlers = {
            'help': self.cmd_help,
            'look': self.cmd_look,
            'l': self.cmd_look,
            'move': self.cmd_move,
            'go': self.cmd_move,
            'north': self.cmd_move_direction,
            'n': self.cmd_move_direction,
            'south': self.cmd_move_direction,
            's': self.cmd_move_direction,
            'east': self.cmd_move_direction,
            'e': self.cmd_move_direction,
            'west': self.cmd_move_direction,
            'w': self.cmd_move_direction,
            'up': self.cmd_move_direction,
            'u': self.cmd_move_direction,
            'down': self.cmd_move_direction,
            'd': self.cmd_move_direction,
            'attack': self.cmd_attack,
            'kill': self.cmd_attack,
            'a': self.cmd_attack,
            'use': self.cmd_use,
            'say': self.cmd_say,
            'shout': self.cmd_shout,
            'who': self.cmd_who,
            'where': self.cmd_where,
            'status': self.cmd_status,
            'stats': self.cmd_status,
            'st': self.cmd_status,
            'rest': self.cmd_rest,
            'bag': self.cmd_bag,
            'inventory': self.cmd_bag,
            'inv': self.cmd_bag,
        }

        handler = handlers.get(cmd)
        if handler:
            if cmd in DIRECTION_ALIASES or cmd in ['north', 'south', 'east', 'west', 'up', 'down']:
                await handler(player, [cmd])
            else:
                await handler(player, args)
        else:
            await self.game_state.send_private_message(
                player.username,
                f'未知命令: {cmd}。输入 help 查看可用命令。',
                'error'
            )

    async def cmd_help(self, player: Player, args: List[str]):
        help_text = '''
==================================================
可用命令列表：

移动:
  move <方向> 或 go <方向>  - 向指定方向移动
  north/n, south/s, east/e, west/w, up/u, down/d  - 直接移动
  例如: move east 或 e

战斗:
  attack <敌人名> 或 kill <敌人名>  - 攻击敌人
  例如: attack 灰狼 或 a 灰狼

道具:
  look bag 或 bag 或 inv  - 查看背包
  use <物品名>  - 使用物品
  例如: use 火符 或 use fuhua

交互:
  look 或 l  - 查看当前房间详情
  say <消息>  - 对当前房间的玩家说话
  shout <消息>  - 全服喊话
  who  - 查看在线玩家
  where  - 查看你所在的位置
  status 或 stats  - 查看你的状态
  rest  - 休息恢复生命值

其他:
  help  - 显示此帮助
  quit/exit  - 退出游戏

可用道具:
  火符(fuhua) - 使用后下一次攻击伤害翻倍
  冰符(bingfu) - 使用后敌人下一次无法反击
  金创药(heal_potion) - 恢复50点生命值
==================================================
'''
        await self.game_state.send_private_message(player.username, help_text)

    async def cmd_look(self, player: Player, args: List[str]):
        if args and args[0].lower() in ['bag', 'inventory', 'inv']:
            await self.cmd_bag(player, args[1:])
            return

        room = self.game_state.rooms.get(player.room_id)
        if not room:
            return

        players_in_room = [p.username for p in self.game_state.get_players_in_room(player.room_id) if p.id != player.id]
        enemies_in_room = self.game_state.get_enemies_in_room(player.room_id)

        description = f'\n--- {room.name} ---\n{room.description}\n'
        
        if players_in_room:
            description += f'\n在这里的玩家: {", ".join(players_in_room)}'
        
        if enemies_in_room:
            enemy_list = ', '.join([f'{e.name}({e.hp}HP)' for e in enemies_in_room])
            description += f'\n敌人: {enemy_list}'
        
        if room.exits:
            description += f'\n出口: {", ".join(room.exits.keys())}'
        
        description += '\n' + '-' * (len(room.name) + 8)
        
        await self.game_state.send_private_message(player.username, description, 'room')

    async def cmd_move(self, player: Player, args: List[str]):
        if not args:
            await self.game_state.send_private_message(player.username, '移动到哪里？用法: move <方向>', 'error')
            return

        direction = args[0].lower()
        direction = DIRECTION_ALIASES.get(direction, direction)

        room = self.game_state.rooms.get(player.room_id)
        if not room:
            return

        if direction not in room.exits:
            await self.game_state.send_private_message(player.username, '那个方向没有路！', 'error')
            return

        enemies = self.game_state.get_enemies_in_room(player.room_id)
        if enemies:
            await self.game_state.send_private_message(
                player.username,
                f'你无法逃跑！{enemies[0].name} 挡住了你的去路！',
                'error'
            )
            return

        old_room_id = player.room_id
        new_room_id = room.exits[direction]
        player.room_id = new_room_id

        direction_names = {'north': '北', 'south': '南', 'east': '东', 'west': '西', 'up': '上', 'down': '下'}
        dir_name = direction_names.get(direction, direction)

        await self.game_state.send_player_room_update(player)
        await self.game_state.send_room_message(old_room_id, f'{player.username} 向{dir_name}离开了。', exclude_username=player.username)
        await self.game_state.send_room_message(new_room_id, f'{player.username} 从{dir_name}边走了进来。', exclude_username=player.username)

        await self.game_state.send_room_update(old_room_id)
        await self.game_state.send_room_update(new_room_id)
        await self.cmd_look(player, [])

    async def cmd_move_direction(self, player: Player, args: List[str]):
        await self.cmd_move(player, args)

    async def cmd_attack(self, player: Player, args: List[str]):
        if not args:
            await self.game_state.send_private_message(player.username, '攻击谁？用法: attack <敌人名>', 'error')
            return

        target_name = ' '.join(args)
        enemies = self.game_state.get_enemies_in_room(player.room_id)
        
        target = None
        for enemy in enemies:
            if enemy.name == target_name or target_name.lower() in enemy.name.lower():
                target = enemy
                break

        if not target:
            await self.game_state.send_private_message(player.username, f'这里没有叫 "{target_name}" 的敌人。', 'error')
            return

        enemy_lock = await self.game_state.get_enemy_lock(target.id)
        
        async with enemy_lock:
            if not target.is_alive():
                await self.game_state.send_private_message(player.username, f'{target.name} 已经被击败了！', 'error')
                return

            damage_multiplier = player.active_effects.pop('damage_multiplier', 1)
            is_frozen = player.active_effects.pop('freeze', False)

            player_damage = player.attack + random.randint(-2, 3)
            if damage_multiplier > 1:
                player_damage = int(player_damage * damage_multiplier)
            
            actual_player_damage = target.take_damage(player_damage)
            
            attack_msg = f'你攻击了 {target.name}，造成 {actual_player_damage} 点伤害！'
            if damage_multiplier > 1:
                attack_msg = f'🔥 {attack_msg}'
            if not target.is_alive():
                attack_msg += f' {target.name} 被击败了！'
            
            await self.game_state.send_private_message(player.username, attack_msg, 'combat')
            await self.game_state.send_room_message(
                player.room_id,
                f'{player.username} 攻击了 {target.name}，造成 {actual_player_damage} 点伤害！{" " + target.name + " 被击败了！" if not target.is_alive() else ""}',
                'combat',
                exclude_username=player.username
            )

            if target.is_alive() and not is_frozen:
                enemy_damage = target.attack + random.randint(-1, 2)
                actual_enemy_damage = player.take_damage(enemy_damage)
                
                enemy_msg = f'{target.name} 反击了你，造成 {actual_enemy_damage} 点伤害！'
                if not player.is_alive():
                    enemy_msg += ' 你被击败了！'
                
                await self.game_state.send_private_message(player.username, enemy_msg, 'combat')
                await self.game_state.send_room_message(
                    player.room_id,
                    f'{target.name} 反击了 {player.username}，造成 {actual_enemy_damage} 点伤害！{" " + player.username + " 被击败了！" if not player.is_alive() else ""}',
                    'combat',
                    exclude_username=player.username
                )
            elif target.is_alive() and is_frozen:
                freeze_msg = f'❄️ {target.name} 被冻住了，无法反击！'
                await self.game_state.send_private_message(player.username, freeze_msg, 'combat')
                await self.game_state.send_room_message(
                    player.room_id,
                    f'❄️ {target.name} 被冻住了，无法反击！',
                    'combat',
                    exclude_username=player.username
                )

        await self.game_state.send_player_state(player)
        await self.game_state.send_room_update(player.room_id)

        if not player.is_alive():
            await asyncio.sleep(1)
            player.hp = player.max_hp
            player.room_id = 'room_entrance'
            await self.game_state.send_private_message(player.username, '你在入口处复活了。', 'system')
            await self.game_state.send_player_state(player)
            await self.game_state.send_room_update('room_entrance')

    async def cmd_say(self, player: Player, args: List[str]):
        if not args:
            await self.game_state.send_private_message(player.username, '说什么？用法: say <消息>', 'error')
            return

        message = ' '.join(args)
        await self.game_state.send_private_message(player.username, f'你说: "{message}"')
        await self.game_state.send_room_message(
            player.room_id,
            f'{player.username} 说: "{message}"',
            exclude_username=player.username
        )

    async def cmd_shout(self, player: Player, args: List[str]):
        if not args:
            await self.game_state.send_private_message(player.username, '喊什么？用法: shout <消息>', 'error')
            return

        message = ' '.join(args)
        await self.game_state.broadcast(f'{player.username} 大喊: "{message}"', 'system')

    async def cmd_who(self, player: Player, args: List[str]):
        online_players = list(self.game_state.players.values())
        if not online_players:
            await self.game_state.send_private_message(player.username, '当前没有玩家在线。')
            return

        player_list = '\n'.join([f'  - {p.username}' for p in online_players])
        await self.game_state.send_private_message(
            player.username,
            f'在线玩家 ({len(online_players)}):\n{player_list}'
        )

    async def cmd_where(self, player: Player, args: List[str]):
        room = self.game_state.rooms.get(player.room_id)
        if room:
            await self.game_state.send_private_message(player.username, f'你当前位于: {room.name}')
        else:
            await self.game_state.send_private_message(player.username, '你在一个未知的地方...')

    async def cmd_status(self, player: Player, args: List[str]):
        status = f'''
--- {player.username} 的状态 ---
生命值: {player.hp}/{player.max_hp}
攻击力: {player.attack}
防御力: {player.defense}
位置: {self.game_state.rooms.get(player.room_id, {}).name if self.game_state.rooms.get(player.room_id) else '未知'}
'''
        await self.game_state.send_private_message(player.username, status)

    async def cmd_rest(self, player: Player, args: List[str]):
        enemies = self.game_state.get_enemies_in_room(player.room_id)
        if enemies:
            await self.game_state.send_private_message(player.username, '战斗中无法休息！', 'error')
            return

        if player.hp >= player.max_hp:
            await self.game_state.send_private_message(player.username, '你的生命值已满。')
            return

        heal_amount = min(20, player.max_hp - player.hp)
        player.hp += heal_amount
        await self.game_state.send_private_message(player.username, f'你休息了一会儿，恢复了 {heal_amount} 点生命值。', 'success')
        await self.game_state.send_player_state(player)

    async def cmd_bag(self, player: Player, args: List[str]):
        if not player.inventory:
            await self.game_state.send_private_message(player.username, '你的背包空空如也...')
            return

        bag_text = '\n--- 你的背包 ---\n'
        for item_id, count in player.inventory.items():
            item = ITEMS.get(item_id)
            if item:
                bag_text += f'  {item.name} x{count}\n'
                bag_text += f'    {item.description}\n'
        
        active_effects = player.active_effects
        if active_effects:
            bag_text += '\n--- 已激活效果 ---\n'
            if 'damage_multiplier' in active_effects:
                bag_text += '  🔥 火符效果：下一次攻击伤害翻倍\n'
            if 'freeze' in active_effects:
                bag_text += '  ❄️ 冰符效果：敌人无法反击\n'
        
        bag_text += '----------------'
        await self.game_state.send_private_message(player.username, bag_text)

    async def cmd_use(self, player: Player, args: List[str]):
        if not args:
            await self.game_state.send_private_message(player.username, '使用什么？用法: use <物品名>', 'error')
            return

        item_name = ' '.join(args).lower()
        
        target_item_id = None
        for item_id, item in ITEMS.items():
            if item_id == item_name or item.name.lower() == item_name or item_name in item.name.lower():
                target_item_id = item_id
                break

        if not target_item_id:
            await self.game_state.send_private_message(player.username, f'没有找到叫 "{item_name}" 的物品。', 'error')
            return

        if not player.has_item(target_item_id):
            item = ITEMS[target_item_id]
            await self.game_state.send_private_message(player.username, f'你没有 {item.name}。', 'error')
            return

        item = ITEMS[target_item_id]
        
        if item.type == 'talisman':
            player.remove_item(target_item_id)
            
            if target_item_id == 'fuhua':
                player.active_effects['damage_multiplier'] = 2
                await self.game_state.send_room_message(
                    player.room_id,
                    f'🔥 {player.username} 扔出了一张着火的纸！空气中弥漫着硫磺的味道...',
                    'system'
                )
                await self.game_state.send_private_message(
                    player.username,
                    '你使用了火符，下一次攻击伤害翻倍！',
                    'success'
                )
            elif target_item_id == 'bingfu':
                player.active_effects['freeze'] = True
                await self.game_state.send_room_message(
                    player.room_id,
                    f'❄️ {player.username} 扔出了一张冒着寒气的符咒！周围温度骤然下降...',
                    'system'
                )
                await self.game_state.send_private_message(
                    player.username,
                    '你使用了冰符，敌人下一次无法反击！',
                    'success'
                )
        
        elif item.type == 'consumable':
            if target_item_id == 'heal_potion':
                if player.hp >= player.max_hp:
                    await self.game_state.send_private_message(player.username, '你的生命值已满，不需要使用金创药。', 'error')
                    return
                
                player.remove_item(target_item_id)
                heal_amount = min(item.effect.get('heal', 50), player.max_hp - player.hp)
                player.hp += heal_amount
                await self.game_state.send_private_message(
                    player.username,
                    f'你喝下了金创药，恢复了 {heal_amount} 点生命值！',
                    'success'
                )
        
        await self.game_state.send_player_state(player)
