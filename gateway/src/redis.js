const Redis = require('ioredis');
require('dotenv').config();

const redisConfig = {
  host: process.env.REDIS_HOST || 'localhost',
  port: parseInt(process.env.REDIS_PORT || '6379'),
  password: process.env.REDIS_PASSWORD || undefined,
  retryDelayOnFailover: 100,
  enableReadyCheck: true,
};

const publisher = new Redis(redisConfig);
const subscriber = new Redis(redisConfig);

publisher.on('connect', () => {
  console.log('[Redis] Publisher connected');
});

publisher.on('error', (err) => {
  console.error('[Redis] Publisher error:', err.message);
});

subscriber.on('connect', () => {
  console.log('[Redis] Subscriber connected');
});

subscriber.on('error', (err) => {
  console.error('[Redis] Subscriber error:', err.message);
});

module.exports = { publisher, subscriber };
