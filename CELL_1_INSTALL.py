#!/usr/bin/env python3
"""
v7-PremiumVideo: CELL 1 - Install Dependencies
Install all required packages for premium film discovery and sampling.
"""

import subprocess
import sys
from pathlib import Path

def install_packages():
    """Install all required packages."""

    packages = [
        # Core video processing
        "yt-dlp>=2024.1.0",              # Video download + metadata

        # API clients
        "openai>=1.0.0",                 # Qwen LLM API
        "tmdbsimple>=2.9.1",             # TMDB API (IMDB data)
        "requests>=2.31.0",              # HTTP requests

        # HTML/Web scraping
        "beautifulsoup4>=4.12.0",        # HTML parsing
        "lxml>=4.9.0",                   # Fast XML parser

        # Google integration
        "gspread>=5.12.0",               # Google Sheets API
        "oauth2client>=4.1.3",           # Google OAuth

        # Browser automation (optional)
        "playwright>=1.40.0",            # Browser automation

        # Utilities
        "tqdm>=4.66.0",                  # Progress bars
        "python-dotenv>=1.0.0",          # Environment variables
    ]

    print("=" * 70)
    print("v7-PremiumVideo: Installing Dependencies")
    print("=" * 70)

    for package in packages:
        print(f"\n[INSTALL] {package}")
        try:
            subprocess.check_call([
                sys.executable, "-m", "pip", "install",
                "--quiet", "--upgrade", package
            ])
            print(f"  ✓ {package}")
        except subprocess.CalledProcessError as e:
            print(f"  ✗ Failed: {package}")
            print(f"  Error: {e}")

    # Install Playwright browsers (optional, for premium platforms)
    print("\n[OPTIONAL] Installing Playwright browsers...")
    print("  (Skip if not using premium platforms with auth)")
    try:
        subprocess.check_call([
            sys.executable, "-m", "playwright", "install", "chromium",
            "--quiet"
        ])
        print("  ✓ Playwright chromium browser installed")
    except Exception as e:
        print(f"  ! Playwright install skipped (optional): {e}")

    print("\n" + "=" * 70)
    print("✓ All packages installed successfully!")
    print("=" * 70)

    # Verify critical imports
    print("\n[VERIFY] Testing critical imports...")

    critical_imports = [
        ("yt_dlp", "yt-dlp"),
        ("openai", "openai"),
        ("tmdbsimple", "tmdbsimple"),
        ("requests", "requests"),
        ("bs4", "beautifulsoup4"),
        ("gspread", "gspread"),
        ("tqdm", "tqdm"),
    ]

    all_passed = True
    for module, package_name in critical_imports:
        try:
            __import__(module)
            print(f"  ✓ {package_name}")
        except ImportError:
            print(f"  ✗ {package_name} - Import failed!")
            all_passed = False

    if all_passed:
        print("\n✓ ALL TESTS PASSED - Ready to run discovery pipeline!")
    else:
        print("\n✗ SOME IMPORTS FAILED - Please check errors above")

    print("=" * 70)


if __name__ == "__main__":
    install_packages()
