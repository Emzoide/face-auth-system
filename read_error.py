content = open('db_error_trace.txt', 'rb').read()
with open('db_error_clean.txt', 'w', encoding='utf-8', errors='replace') as f:
    f.write(content.decode('latin-1'))
print("Wrote db_error_clean.txt")
