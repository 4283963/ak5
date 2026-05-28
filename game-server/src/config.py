import os
from dotenv import load_dotenv

load_dotenv()

REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
REDIS_PORT = int(os.getenv('REDIS_PORT', '6379'))
REDIS_PASSWORD = os.getenv('REDIS_PASSWORD', None)
TICK_RATE = int(os.getenv('TICK_RATE', '10'))

CHANNEL_COMMANDS = 'mud:commands'
CHANNEL_EVENTS = 'mud:events'
