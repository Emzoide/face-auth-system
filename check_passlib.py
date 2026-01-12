from passlib.context import CryptContext
try:
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    hash = pwd_context.hash("admin123")
    print(f"HASH: {hash}")
    verify = pwd_context.verify("admin123", hash)
    print(f"VERIFY: {verify}")
except Exception as e:
    import traceback
    traceback.print_exc()
