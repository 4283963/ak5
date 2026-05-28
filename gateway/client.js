const io = require('socket.io-client');
const readline = require('readline');

const SERVER_URL = process.env.SERVER_URL || 'http://localhost:3000';

console.log('==================================================');
console.log('  复古MUD客户端');
console.log(`  连接到: ${SERVER_URL}`);
console.log('==================================================');

const socket = io(SERVER_URL, {
  transports: ['websocket'],
});

const rl = readline.createInterface({
  input: process.stdin,
  output: process.stdout,
  prompt: '> ',
});

let isLoggedIn = false;
let currentUsername = null;

function printMessage(content, type = 'info') {
  const prefix = {
    error: '【错误】',
    success: '【成功】',
    info: '',
    combat: '【战斗】',
    system: '【系统】',
    room: '【房间】',
  };
  console.log(`${prefix[type] || ''}${content}`);
}

socket.on('connect', () => {
  console.log('[已连接到服务器]');
});

socket.on('connected', (data) => {
  console.log(data.motd);
  rl.prompt();
});

socket.on('login_success', (data) => {
  isLoggedIn = true;
  currentUsername = data.username;
  printMessage(data.message, 'success');
  rl.setPrompt(`${currentUsername}> `);
  rl.prompt();
});

socket.on('message', (data) => {
  console.log();
  printMessage(data.content, data.type);
  rl.prompt();
});

socket.on('player_state', (state) => {
  console.log();
  console.log('--- 你的状态 ---');
  console.log(`生命值: ${state.hp}/${state.maxHp}`);
  console.log(`攻击力: ${state.attack}`);
  console.log(`防御力: ${state.defense}`);
  console.log(`位置: ${state.room}`);
  console.log('----------------');
  rl.prompt();
});

socket.on('room_update', (data) => {
  console.log();
  console.log(`--- ${data.name} ---`);
  console.log(data.description);
  if (data.players && data.players.length > 0) {
    console.log(`在这里的玩家: ${data.players.join(', ')}`);
  }
  if (data.enemies && data.enemies.length > 0) {
    console.log(`敌人: ${data.enemies.map(e => `${e.name}(${e.hp}HP)`).join(', ')}`);
  }
  if (data.exits && data.exits.length > 0) {
    console.log(`出口: ${data.exits.join(', ')}`);
  }
  console.log('----------------');
  rl.prompt();
});

socket.on('disconnect', () => {
  console.log('[已断开连接]');
  process.exit(0);
});

socket.on('connect_error', (err) => {
  console.error(`[连接错误] ${err.message}`);
  process.exit(1);
});

rl.on('line', (line) => {
  const input = line.trim();
  
  if (!input) {
    rl.prompt();
    return;
  }

  if (input === 'quit' || input === 'exit') {
    console.log('再见！');
    socket.disconnect();
    process.exit(0);
  }

  if (!isLoggedIn && input.toLowerCase().startsWith('login ')) {
    const username = input.slice(6).trim();
    socket.emit('login', { username });
  } else if (!isLoggedIn) {
    printMessage('请先登录！使用: login <用户名>', 'error');
    rl.prompt();
  } else {
    socket.emit('command', { command: input });
  }
});

rl.on('close', () => {
  socket.disconnect();
  process.exit(0);
});
