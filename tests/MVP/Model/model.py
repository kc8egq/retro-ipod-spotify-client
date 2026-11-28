import os 
from dotenv import load_dotenv
import redis

load_dotenv()
debug = os.getenv('DEBUG')

redis_host = os.getenv('REDIS_HOST','localhost')
redis_port = os.getenv('REDIS_PORT','6379')

redis_client = redis.StrictRedis(host=redis_host, port=redis_port, decode_responses=True)

class Model:
    def __init__(self):
        self.name = ""
    
    def set_name(self, name):
        
        self.name = name
        redis_client.set('name',name)
        
    def get_greeting(self):
        cached_name = redis_client.get('name')
        if cached_name:
            self.name = cached_name
        return f"Hello, {self.name}! The debug message is set to {debug}"
        
