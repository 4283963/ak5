const http = require('http');
const { Server } = require('socket.io');
require('dotenv').config();

const { setupSocketHandlers } = require('./socketHandler');

const PORT = process.env.PORT || 3000;

const server = http.createServer((req, res) => {
  if (req.url === '/health') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ status: 'ok', service: 'mud-gateway', timestamp: Date.now() }));
  } else {
    res.writeHead(200, { 'Content-Type': 'text/plain' });
    res.end('MUD Gateway Server - Use WebSocket to connect\n');
  }
});

const io = new Server(server, {
  cors: {
    origin: '*',
    methods: ['GET', 'POST'],
  },
});

setupSocketHandlers(io);

server.listen(PORT, () => {
  console.log('==================================================');
  console.log('  复古MUD网关服务已启动');
  console.log(`  监听端口: ${PORT}`);
  console.log(`  健康检查: http://localhost:${PORT}/health`);
  console.log('==================================================');
});
