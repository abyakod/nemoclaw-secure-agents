import sys
import os
print("Checking environment...")
print(f"CWD: {os.getcwd()}")
print(f"Python: {sys.version}")
try:
    import requests
    print("requests: OK")
except ImportError:
    print("requests: MISSING")
print("TEST COMPLETE")
