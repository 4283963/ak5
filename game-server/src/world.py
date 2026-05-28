from typing import Dict
from models import Room, Enemy


def create_world() -> tuple[Dict[str, Room], Dict[str, Enemy]]:
    rooms = {}
    enemies = {}

    rooms['room_entrance'] = Room(
        id='room_entrance',
        name='迷雾森林入口',
        description='你站在一片古老森林的入口。浓雾弥漫，空气中弥漫着潮湿的泥土气息。一条小径向东延伸，通向森林深处。北边似乎有一个山洞。',
        exits={'east': 'room_forest1', 'north': 'room_cave'}
    )

    rooms['room_forest1'] = Room(
        id='room_forest1',
        name='幽暗森林',
        description='高大的古树遮天蔽日，只有微弱的阳光透过树叶洒下。西边是入口，东边传来潺潺的流水声。',
        exits={'west': 'room_entrance', 'east': 'room_river', 'south': 'room_clearing'},
        enemy_ids=['enemy_wolf1']
    )

    enemies['enemy_wolf1'] = Enemy(
        id='enemy_wolf1',
        name='灰狼',
        hp=50,
        max_hp=50,
        attack=8,
        defense=2,
        room_id='room_forest1',
        description='一只饥饿的灰狼，眼睛在黑暗中闪烁着危险的光芒。'
    )

    rooms['room_river'] = Room(
        id='room_river',
        name='清澈小溪',
        description='一条清澈的小溪横穿小径，溪水冰凉刺骨。小溪旁有一块大石头，上面刻着奇怪的符文。',
        exits={'west': 'room_forest1', 'north': 'room_ruins'},
        enemy_ids=['enemy_slime1']
    )

    enemies['enemy_slime1'] = Enemy(
        id='enemy_slime1',
        name='史莱姆',
        hp=30,
        max_hp=30,
        attack=5,
        defense=1,
        room_id='room_river',
        description='一团绿色的黏液生物，缓慢地向你移动。'
    )

    rooms['room_cave'] = Room(
        id='room_cave',
        name='黑暗洞穴',
        description='洞穴内伸手不见五指，一股阴冷的气息从深处吹来。洞壁上似乎有些发光的苔藓。',
        exits={'south': 'room_entrance', 'east': 'room_cave_depth'},
        enemy_ids=['enemy_bat1']
    )

    enemies['enemy_bat1'] = Enemy(
        id='enemy_bat1',
        name='巨型蝙蝠',
        hp=40,
        max_hp=40,
        attack=10,
        defense=1,
        room_id='room_cave',
        description='一只翼展两米的巨型蝙蝠，倒挂在洞顶盯着你。'
    )

    rooms['room_cave_depth'] = Room(
        id='room_cave_depth',
        name='洞穴深处',
        description='洞穴深处有一个地下湖，湖中央的小岛上似乎有什么东西在发光。空气中弥漫着硫磺的味道。',
        exits={'west': 'room_cave'},
        enemy_ids=['enemy_boss']
    )

    enemies['enemy_boss'] = Enemy(
        id='enemy_boss',
        name='火焰魔王',
        hp=200,
        max_hp=200,
        attack=25,
        defense=10,
        room_id='room_cave_depth',
        description='传说中的火焰魔王，它的身体由熔岩构成，每一步都让地面颤抖。这是这片土地的终极BOSS！'
    )

    rooms['room_clearing'] = Room(
        id='room_clearing',
        name='林间空地',
        description='一片阳光充足的空地，中央有一棵巨大的橡树。树上挂着一个旧木牌，写着"安全区域"。',
        exits={'north': 'room_forest1'}
    )

    rooms['room_ruins'] = Room(
        id='room_ruins',
        name='古代遗迹',
        description='一片古老的废墟，断壁残垣诉说着往日的辉煌。地上散落着一些古老的金币和武器残骸。',
        exits={'south': 'room_river'},
        enemy_ids=['enemy_skeleton1']
    )

    enemies['enemy_skeleton1'] = Enemy(
        id='enemy_skeleton1',
        name='骷髅战士',
        hp=60,
        max_hp=60,
        attack=12,
        defense=5,
        room_id='room_ruins',
        description='一具古老的骷髅，穿着生锈的盔甲，手中握着一把残破的剑。'
    )

    return rooms, enemies
