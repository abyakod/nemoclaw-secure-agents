import sys
import traceback
import os

print("DEBUG RUNNER START")
try:
    print(f"CWD: {os.getcwd()}")
    print(f"PYTHONPATH: {os.environ.get('PYTHONPATH', '')}")
    print("IMPORTING ai_data_fetcher")
    from agent1_ai_digest import ai_data_fetcher as fetcher
    print("IMPORT SUCCESS")
    print("CALLING fetch_all")
    data = fetcher.fetch_all()
    print("CALL SUCCESS")
    print(f"DATA KEYS: {data.keys()}")
except Exception as e:
    print(f"EXCEPTION: {type(e).__name__}: {e}")
    traceback.print_exc()
except BaseException as e:
    print(f"BASE EXCEPTION: {type(e).__name__}: {e}")
    traceback.print_exc()
print("DEBUG RUNNER END")
