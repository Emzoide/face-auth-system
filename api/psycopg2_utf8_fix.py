"""
Psycopg2 UTF-8 Fix for Windows
This module MUST be imported before any database operations to prevent UnicodeDecodeError.
"""
import os
import sys

# Set UTF-8 encoding for all environment operations
os.environ['PGCLIENTENCODING'] = 'UTF8'
os.environ['LANG'] = 'C.UTF-8'
os.environ['LC_ALL'] = 'C.UTF-8'

# Patch sys.getfilesystemencoding to return UTF-8
_original_getfilesystemencoding = sys.getfilesystemencoding

def _patched_getfilesystemencoding():
    """Return UTF-8 instead of the Windows default encoding."""
    return 'utf-8'

sys.getfilesystemencoding = _patched_getfilesystemencoding

# Now it's safe to import psycopg2
try:
    import psycopg2
    import psycopg2.extensions
    
    # Register UTF-8 as the default client encoding
    psycopg2.extensions.register_type(psycopg2.extensions.UNICODE)
    psycopg2.extensions.register_type(psycopg2.extensions.UNICODEARRAY)
    
    print("[OK] Psycopg2 UTF-8 fix applied successfully")
except ImportError:
    print("[WARNING] psycopg2 not installed")
except Exception as e:
    print(f"[WARNING] Error applying psycopg2 fix: {e}")
finally:
    # Restore original function
    sys.getfilesystemencoding = _original_getfilesystemencoding
