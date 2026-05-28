const { v4: uuidv4 } = require('uuid');
const { publisher, subscriber } = require('./redis');

const CHANNELS = {
  COMMANDS: 'mud:commands',
  EVENTS: 'mud:events',
};

const playerSockets = new Map();
const socketPlayers = new Map();
const playerRooms = new Map();

function setupSocketHandlers(io) {
  subscriber.subscribe(CHANNELS.EVENTS, (err) => {
    if (err) {
      console.error('[Redis] Failed to subscribe to events channel:', err);
    } else {
      console.log('[Redis] Subscribed to events channel');
    }
  });

  subscriber.on('message', (channel, message) => {
    if (channel === CHANNELS.EVENTS) {
      handleGameEvent(message, io);
    }
  });

  io.on('connection', (socket) => {
    console.log(`[Socket] New connection: ${socket.id}`);

    socket.on('login', (data) => {
      handleLogin(socket, data);
    });

    socket.on('command', (data) => {
      handleCommand(socket, data);
    });

    socket.on('disconnect', () => {
      handleDisconnect(socket);
    });

    socket.emit('connected', {
      message: '欢迎来到复古MUD世界！请先登录。',
      motd: '==================================================\n' +
            '         复古MUD - 文字的奇幻世界\n' +
            '==================================================\n' +
            '  输入 help 查看可用命令\n' +
            '  输入 login <用户名> 登录游戏\n' +
            '==================================================',
    });
  });
}

function handleLogin(socket, data) {
  const username = data?.username?.trim();
  
  if (!username) {
    socket.emit('message', { type: 'error', content: '用户名不能为空！' });
    return;
  }

  if (playerSockets.has(username)) {
    socket.emit('message', { type: 'error', content: '该用户已在线！' });
    return;
  }

  const playerId = uuidv4();
  const playerInfo = {
    id: playerId,
    username,
    socketId: socket.id,
    loginTime: Date.now(),
  };

  playerSockets.set(username, socket);
  socketPlayers.set(socket.id, playerInfo);

  publisher.publish(CHANNELS.COMMANDS, JSON.stringify({
    type: 'login',
    playerId,
    username,
    timestamp: Date.now(),
  }));

  socket.emit('login_success', {
    playerId,
    username,
    message: `欢迎，${username}！你已进入游戏世界。`,
  });

  console.log(`[Login] ${username} (${playerId}) logged in`);
}

function handleCommand(socket, data) {
  const playerInfo = socketPlayers.get(socket.id);
  
  if (!playerInfo) {
    socket.emit('message', { type: 'error', content: '请先登录！使用 login <用户名>' });
    return;
  }

  const rawCommand = data?.command?.trim();
  
  if (!rawCommand) {
    socket.emit('message', { type: 'error', content: '命令不能为空！' });
    return;
  }

  const [cmd, ...args] = rawCommand.split(/\s+/);
  
  const commandMessage = {
    type: 'command',
    playerId: playerInfo.id,
    username: playerInfo.username,
    command: cmd.toLowerCase(),
    args,
    raw: rawCommand,
    timestamp: Date.now(),
  };

  publisher.publish(CHANNELS.COMMANDS, JSON.stringify(commandMessage));
  console.log(`[Command] ${playerInfo.username}: ${rawCommand}`);
}

function handleDisconnect(socket) {
  const playerInfo = socketPlayers.get(socket.id);
  
  if (playerInfo) {
    const oldRoom = playerRooms.get(playerInfo.username);
    if (oldRoom) {
      socket.leave(oldRoom);
      playerRooms.delete(playerInfo.username);
    }
    
    playerSockets.delete(playerInfo.username);
    socketPlayers.delete(socket.id);

    publisher.publish(CHANNELS.COMMANDS, JSON.stringify({
      type: 'logout',
      playerId: playerInfo.id,
      username: playerInfo.username,
      timestamp: Date.now(),
    }));

    console.log(`[Logout] ${playerInfo.username} disconnected`);
  } else {
    console.log(`[Socket] Anonymous disconnected: ${socket.id}`);
  }
}

function joinRoom(socket, username, roomId) {
  const oldRoom = playerRooms.get(username);
  if (oldRoom && oldRoom !== roomId) {
    socket.leave(oldRoom);
  }
  socket.join(roomId);
  playerRooms.set(username, roomId);
  console.log(`[Room] ${username} joined room: ${roomId}`);
}

function handleGameEvent(message, io) {
  try {
    const event = JSON.parse(message);
    
    switch (event.type) {
      case 'broadcast':
        io.emit('message', {
          type: event.messageType || 'info',
          content: event.content,
          timestamp: event.timestamp,
        });
        break;

      case 'room_broadcast':
        if (event.roomId) {
          const excludeSocket = event.excludeUsername 
            ? playerSockets.get(event.excludeUsername) 
            : null;
          
          const roomSockets = io.sockets.adapter.rooms.get(event.roomId);
          if (roomSockets) {
            for (const socketId of roomSockets) {
              if (!excludeSocket || socketId !== excludeSocket.id) {
                const targetSocket = io.sockets.sockets.get(socketId);
                if (targetSocket) {
                  targetSocket.emit('message', {
                    type: event.messageType || 'info',
                    content: event.content,
                    timestamp: event.timestamp,
                  });
                }
              }
            }
          }
        }
        break;

      case 'private_message':
        if (event.username) {
          const socket = playerSockets.get(event.username);
          if (socket) {
            socket.emit('message', {
              type: event.messageType || 'info',
              content: event.content,
              timestamp: event.timestamp,
            });
          }
        }
        break;

      case 'player_state':
        if (event.username) {
          const socket = playerSockets.get(event.username);
          if (socket) {
            socket.emit('player_state', event.state);
          }
        }
        break;

      case 'room_update':
        if (event.roomId) {
          io.to(event.roomId).emit('room_update', event.data);
        }
        break;

      case 'player_room_update':
        if (event.username && event.roomId) {
          const socket = playerSockets.get(event.username);
          if (socket) {
            joinRoom(socket, event.username, event.roomId);
          }
        }
        break;

      default:
        console.log('[Game Event] Unknown event type:', event.type);
    }
  } catch (err) {
    console.error('[Game Event] Failed to parse event:', err.message);
  }
}

module.exports = { setupSocketHandlers };
