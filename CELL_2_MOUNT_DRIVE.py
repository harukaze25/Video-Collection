#!/usr/bin/env python3
"""
v7-PremiumVideo: CELL 2 - Mount Google Drive
Mount Google Drive and set up output directory structure.
"""

import os
from pathlib import Path

def mount_google_drive():
    """Mount Google Drive in Colab."""
    try:
        from google.colab import drive
        print("[DRIVE] Mounting Google Drive...")
        drive.mount('/content/drive')
        print("✓ Google Drive mounted successfully at /content/drive")
        return True
    except ImportError:
        print("⚠️  Not running in Google Colab - Drive mount skipped")
        print("   Running in local mode")
        return False
    except Exception as e:
        print(f"✗ Failed to mount Google Drive: {e}")
        return False


def setup_output_paths():
    """Configure output paths for Google Drive storage."""

    # Check if running in Colab
    is_colab = Path("/content").exists()

    if is_colab:
        # Google Drive base path
        drive_base = Path("/content/drive/MyDrive/v7_PremiumVideo")
        print(f"[SETUP] Using Google Drive: {drive_base}")
    else:
        # Local development path
        drive_base = Path.cwd() / "output"
        print(f"[SETUP] Using local path: {drive_base}")

    # Create directory structure
    paths = {
        "base": drive_base,
        "clips": drive_base / "clips",
        "manifests": drive_base / "manifests",
        "cache": drive_base / "cache",
        "logs": drive_base / "logs",
        "metadata": drive_base / "metadata",
    }

    print("\n[CREATE] Setting up directories...")
    for name, path in paths.items():
        path.mkdir(parents=True, exist_ok=True)
        print(f"  ✓ {name:12s} → {path}")

    # Set environment variable for CELL_3 and CELL_4
    os.environ['OUTPUT_BASE'] = str(drive_base)
    print(f"\n✓ OUTPUT_BASE set to: {drive_base}")

    return paths


def main():
    """Main entry point."""
    print("=" * 70)
    print("v7-PremiumVideo: Google Drive Setup")
    print("=" * 70)

    # Mount Drive (if in Colab)
    mounted = mount_google_drive()

    # Setup paths
    print()
    paths = setup_output_paths()

    print("\n" + "=" * 70)
    if mounted:
        print("✓ Google Drive mounted and paths configured!")
    else:
        print("✓ Local paths configured!")
    print("=" * 70)

    print("\n[READY] You can now run CELL_3 for discovery")

    return paths


if __name__ == "__main__":
    main()
