with open("test_inline_output.txt", "rb") as f:
    content = f.read()
    print(content.decode("utf-8", errors="replace"))
