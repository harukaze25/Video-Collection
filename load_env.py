#!/usr/bin/env python3
"""
Load environment variables from .env file.
Run this at the start of each cell in Colab to load API keys.
"""

import os
from pathlib import Path

def load_env():
    """Load .env file if it exists."""
    env_file = Path(__file__).parent / ".env"

    if not env_file.exists():
        print("[INFO] No .env file found. Using environment defaults.")
        return

    print("[ENV] Loading API keys from .env file...")
    loaded_count = 0

    with open(env_file, 'r') as f:
        for line in f:
            line = line.strip()

            # Skip comments and empty lines
            if not line or line.startswith('#'):
                continue

            # Parse KEY=VALUE
            if '=' in line:
                key, value = line.split('=', 1)
                key = key.strip()
                value = value.strip()

                # Set environment variable if not already set
                if value and key not in os.environ:
                    os.environ[key] = value
                    loaded_count += 1
                    print(f"  ✓ {key}")

    print(f"[ENV] Loaded {loaded_count} environment variables")

if __name__ == "__main__":
    load_env()

    # Verify critical keys
    print("\n[VERIFY] Checking API keys...")

    qwen_key = os.getenv("QWEN_API_KEY", "")
    if qwen_key:
        print(f"  ✓ QWEN_API_KEY: {qwen_key[:10]}...{qwen_key[-4:]}")
    else:
        print("  ✗ QWEN_API_KEY: Not set")

    tmdb_key = os.getenv("TMDB_API_KEY", "")
    if tmdb_key:
        print(f"  ✓ TMDB_API_KEY: {tmdb_key[:10]}...{tmdb_key[-4:]}")
    else:
        print("  ! TMDB_API_KEY: Not set (optional)")

    use_llm = os.getenv("USE_LLM", "1")
    print(f"  ✓ USE_LLM: {use_llm}")
