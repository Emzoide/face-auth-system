import sys
sys.path.insert(0, '.')

# Force fresh import
if 'api.main' in sys.modules:
    del sys.modules['api.main']
if 'api.routers.admin' in sys.modules:
    del sys.modules['api.routers.admin']

from api.main import app

print("=" * 60)
print("CHECKING MAIN APP ROUTES")
print("=" * 60)

routes = [r for r in app.routes if hasattr(r, 'path')]
print(f"\nTotal routes: {len(routes)}")
print("\nAll routes:")
for r in routes:
    print(f"  {r.path}")

admin_routes = [r for r in routes if '/admin' in r.path]
print(f"\nAdmin routes found: {len(admin_routes)}")
for r in admin_routes:
    print(f"  {r.path}")

if len(admin_routes) == 0:
    print("\n❌ PROBLEM: No admin routes found!")
    print("\nChecking if admin router was imported...")
    from api.routers import admin
    print(f"Admin router routes: {[r.path for r in admin.router.routes]}")
else:
    print("\n✅ Admin routes are registered!")
