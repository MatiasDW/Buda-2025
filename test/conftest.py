# tests/conftest.py
import os, sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SRC_DIR  = os.path.join(BASE_DIR, 'src')

# Permite importar "from src.app..." y también "from app..." si hicieras eso
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)   # para 'src'
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)    # para 'app'
