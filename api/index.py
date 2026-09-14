import sys
import os

# Add parent directory and voyage directory to Python path for serverless imports
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
voyage_dir = os.path.join(project_root, 'voyage')

if voyage_dir not in sys.path:
    sys.path.insert(0, voyage_dir)

from project import app

# Export WSGI app object for Vercel Python serverless runtime
app = app
