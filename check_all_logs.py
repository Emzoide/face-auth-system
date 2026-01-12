import os
files = ["middleware_error_log.txt", "global_exception_log.txt", "error_log.txt"]
for f in files:
    if os.path.exists(f):
        size = os.path.getsize(f)
        print(f"{f}: {size} bytes")
        if size > 0:
            with open(f, "rb") as file:
                content = file.read()
                decoded = content.decode("latin-1", errors="replace")
                print(f"  Last 500 chars: {decoded[-500:]}")
    else:
        print(f"{f}: NOT FOUND")
