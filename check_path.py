import sys
import os
print(f"CWD: {os.getcwd()}")
print(f"sys.path: {sys.path}")
import api
print(f"api package location: {api.__file__}")
try:
    import api.main
    print(f"api.main location: {api.main.__file__}")
except ImportError as e:
    print(f"Could not import api.main: {e}")

try:
    import api.main_v2
    print(f"api.main_v2 location: {api.main_v2.__file__}")
except ImportError as e:
    print(f"Could not import api.main_v2: {e}")
