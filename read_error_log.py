with open("middleware_error_log.txt", "rb") as f:
    content = f.read()
    decoded = content.decode("latin-1", errors="replace")
    # Write to clean file
    with open("error_clean.txt", "w", encoding="utf-8", errors="replace") as out:
        out.write(decoded)
    print("Wrote error_clean.txt")
    # Print last 2000 chars
    print(decoded[-2000:])
