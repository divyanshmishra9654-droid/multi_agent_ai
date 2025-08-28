import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SERPAI_API_KEY = os.getenv('SERPAI_API_KEY')
    TAVILY_API_KEY = os.getenv('TAVILY_API_KEY')
