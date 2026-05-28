# 复古MUD游戏后台

一个分布式架构的复古风格文字MUD联机游戏后台。

## 架构说明

```
┌─────────────────┐      WebSocket       ┌─────────────────┐
│   玩家终端      │ ───────────────────> │  Node.js网关    │
│  (client.js)    │ <─────────────────── │  (Socket.io)    │
└─────────────────┘                      └────────┬────────┘
                                                  │
                                          Redis Pub/Sub
                                                  │
                                                  ▼
                                         ┌─────────────────┐
                                         │ Python逻辑服务  │
                                         │  (Aiohttp)      │
                                         └─────────────────┘
```

### 组件说明

1. **Node.js网关服务** (`gateway/`)
   - 使用 Socket.io 维持玩家长连接
   - 接收玩家指令并通过 Redis 发布到命令频道
   - 订阅游戏事件频道，实时向玩家广播消息

2. **Python游戏逻辑服务** (`game-server/`)
   - 使用 Aiohttp 提供HTTP健康检查
   - 订阅 Redis 命令频道，处理玩家指令
   - 管理游戏状态（玩家、房间、怪物）
   - 实现战斗系统、移动系统、聊天系统
   - 将游戏结果通过 Redis 发布到事件频道

3. **Redis**
   - 作为消息队列，使用 Pub/Sub 模式实现服务间通信
   - `mud:commands` - 玩家命令频道（网关 -> 逻辑服务）
   - `mud:events` - 游戏事件频道（逻辑服务 -> 网关）

## 目录结构

```
ak5/
├── gateway/                    # Node.js 网关服务
│   ├── src/
│   │   ├── server.js          # 服务入口
│   │   ├── redis.js           # Redis连接管理
│   │   └── socketHandler.js   # Socket.io事件处理
│   ├── client.js              # 终端客户端
│   ├── package.json
│   └── .env.example
├── game-server/                # Python 游戏逻辑服务
│   ├── src/
│   │   ├── server.py          # 服务入口
│   │   ├── config.py          # 配置管理
│   │   ├── models.py          # 数据模型
│   │   ├── world.py           # 游戏世界地图
│   │   ├── game_state.py      # 游戏状态管理
│   │   └── commands.py        # 命令处理器
│   ├── requirements.txt
│   └── .env.example
└── README.md
```

## 快速开始

### 前置要求

- Node.js >= 16
- Python >= 3.9
- Redis >= 6

### 1. 启动 Redis

```bash
# 使用 Docker
docker run -d -p 6379:6379 redis:alpine

# 或使用本地安装的 Redis
redis-server
```

### 2. 启动网关服务

```bash
cd gateway
npm install
cp .env.example .env
npm start
```

网关服务将在 `http://localhost:3000` 启动。

### 3. 启动游戏逻辑服务

```bash
cd game-server
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python src/server.py
```

逻辑服务将在 `http://localhost:8080` 提供健康检查。

### 4. 启动客户端（多个终端）

```bash
cd gateway
npm run client
```

## 游戏命令

### 基础命令

| 命令 | 说明 | 示例 |
|------|------|------|
| `login <用户名>` | 登录游戏 | `login 张三` |
| `help` | 查看帮助 | `help` |
| `look` / `l` | 查看当前房间 | `look` |
| `who` | 查看在线玩家 | `who` |
| `where` | 查看当前位置 | `where` |
| `status` / `stats` | 查看状态 | `status` |
| `rest` | 休息恢复生命 | `rest` |
| `quit` / `exit` | 退出游戏 | `quit` |

### 移动命令

| 命令 | 说明 | 示例 |
|------|------|------|
| `move <方向>` | 向指定方向移动 | `move east` |
| `go <方向>` | 同上 | `go east` |
| `north` / `n` | 向北 | `n` |
| `south` / `s` | 向南 | `s` |
| `east` / `e` | 向东 | `e` |
| `west` / `w` | 向西 | `w` |
| `up` / `u` | 向上 | `u` |
| `down` / `d` | 向下 | `d` |

### 战斗命令

| 命令 | 说明 | 示例 |
|------|------|------|
| `attack <敌人>` | 攻击敌人 | `attack 灰狼` |
| `kill <敌人>` | 同上 | `kill 灰狼` |
| `a <敌人>` | 同上 | `a 灰狼` |

### 聊天命令

| 命令 | 说明 | 示例 |
|------|------|------|
| `say <消息>` | 对当前房间说话 | `say 你好！` |
| `shout <消息>` | 全服喊话 | `shout 有人吗？` |

## 游戏世界地图

```
                    ┌─────────────┐
                    │  古代遗迹   │
                    │ (骷髅战士)  │
                    └──────┬──────┘
                           │ north
                           ▼
                    ┌─────────────┐
                    │  清澈小溪   │
                    │ (史莱姆)    │
                    └──────┬──────┘
                           │ west
┌──────────┐        ┌─────────────┐        ┌──────────┐
│ 黑暗洞穴 │ ◀───── │  幽暗森林   │ ──────▶ │ 林间空地 │
│(巨型蝙蝠)│  east  │  (灰狼)     │  south  │ (安全区) │
└────┬─────┘        └──────┬──────┘        └──────────┘
     │ east                │ west
     ▼                     ▼
┌─────────────┐     ┌─────────────┐
│ 洞穴深处    │     │ 迷雾森林入口│
│ (火焰魔王)  │     │  (出生点)   │
└─────────────┘     └─────────────┘
```

## 健康检查

- 网关服务: `http://localhost:3000/health`
- 逻辑服务: `http://localhost:8080/health`

## 扩展开发

### 添加新命令

在 `game-server/src/commands.py` 中添加新的命令处理方法，并在 `handle` 方法的 `handlers` 字典中注册。

### 添加新房间

在 `game-server/src/world.py` 的 `create_world` 函数中添加新的 `Room` 对象，并配置出口连接。

### 添加新怪物

在 `game-server/src/world.py` 的 `create_world` 函数中添加新的 `Enemy` 对象，并将其ID添加到对应房间的 `enemy_ids` 列表中。

## License

MIT
