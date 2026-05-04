# config.py
import os
from dotenv import load_dotenv
load_dotenv('key.env')

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-key')
    DATABASE = 'gimnasio.db'