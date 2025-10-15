#!/usr/bin/env python3
"""
v7-PremiumVideo: CELL 4 - Video Sampling Pipeline
Download 5-minute video samples from top films discovered in CELL_3.
Strategy: Select top 10 films per category by quality_score, extract 5min samples.
"""

import os
import subprocess
import hashlib
import csv
import re
from pathlib import Path
from typing import Dict, List, Optional, Any
from tqdm import tqdm


# ============================================================================
# CONFIGURATION
# ============================================================================

class Config:
    """Sampling configuration."""

    # Paths
    WORKING_DIR = Path.cwd()
    OUTPUT_BASE = Path(os.getenv("OUTPUT_BASE", str(WORKING_DIR / "output")))

    CLIPS_DIR = OUTPUT_BASE / "clips"
    MANIFESTS_DIR = OUTPUT_BASE / "manifests"
    CACHE_DIR = OUTPUT_BASE / "cache"

    DISCOVERY_CSV = MANIFESTS_DIR / "discovery_report.csv"
    SAMPLES_CSV = MANIFESTS_DIR / "samples_manifest.csv"
    SAMPLES_STATE = CACHE_DIR / "sampled_films.json"

    # Sampling strategy
    SAMPLES_PER_CATEGORY = 10      # Top 10 by quality_score per category
    SAMPLE_DURATION_SECONDS = 300  # 5 minutes

    # Sample extraction strategy
    SAMPLE_START_SECONDS = 300     # Start at 5:00 (skip intro/credits)
    # End = START + DURATION = 5:00 to 10:00

    # Video format
    OUTPUT_FORMAT = "mp4"
    VIDEO_CODEC = "libx264"
    AUDIO_CODEC = "aac"
    CRF = 23  # Quality (lower = better, 18-28 recommended)


# ============================================================================
# VIDEO SAMPLER
# ============================================================================

class VideoSampler:
    """Download and extract 5-minute video samples."""

    def __init__(self, config: Config):
        self.config = config
        self.config.CLIPS_DIR.mkdir(parents=True, exist_ok=True)

    def download_and_sample(self, film: Dict[str, Any]) -> Optional[str]:
        """
        Download video and extract 5-minute sample.

        Args:
            film: Film metadata dict with url, title, category, etc.

        Returns:
            Path to saved clip, or None if failed
        """
        url = film['url']
        category = film['category']
        language = film['language']
        genre = film['genre']

        # Generate safe filename
        url_hash = hashlib.md5(url.encode()).hexdigest()[:12]
        safe_title = self._sanitize_filename(film.get('title', 'unknown'))
        clip_filename = f"{language}_{genre}_{safe_title}_{url_hash}.{self.config.OUTPUT_FORMAT}"

        # Create category subdirectory
        category_dir = self.config.CLIPS_DIR / language / genre
        category_dir.mkdir(parents=True, exist_ok=True)

        clip_path = category_dir / clip_filename

        # Skip if already exists
        if clip_path.exists():
            print(f"  ✓ Already exists: {clip_filename}")
            return str(clip_path)

        try:
            # Download video
            temp_video = self.config.CLIPS_DIR / f"temp_{url_hash}.%(ext)s"

            print(f"  [DOWNLOAD] {safe_title}...")

            download_cmd = [
                "yt-dlp",
                "-f", "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
                "-o", str(temp_video),
                "--no-warnings",
                "--no-playlist",
                url
            ]

            subprocess.run(
                download_cmd,
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=300  # 5 min timeout per download
            )

            # Find downloaded file
            temp_files = list(self.config.CLIPS_DIR.glob(f"temp_{url_hash}.*"))
            if not temp_files:
                print(f"  ✗ Download failed: {url}")
                return None

            temp_path = temp_files[0]

            print(f"  [EXTRACT] Creating 5min sample...")

            # Extract 5-minute sample using ffmpeg
            # Strategy: Extract from 5:00 to 10:00 (avoid intro/credits)
            sample_cmd = [
                "ffmpeg",
                "-i", str(temp_path),
                "-ss", str(self.config.SAMPLE_START_SECONDS),
                "-t", str(self.config.SAMPLE_DURATION_SECONDS),
                "-c:v", self.config.VIDEO_CODEC,
                "-crf", str(self.config.CRF),
                "-c:a", self.config.AUDIO_CODEC,
                "-y",  # Overwrite
                str(clip_path)
            ]

            subprocess.run(
                sample_cmd,
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=120  # 2 min timeout for extraction
            )

            # Clean up temp file
            temp_path.unlink()

            print(f"  ✓ Saved: {clip_path.relative_to(self.config.CLIPS_DIR)}")

            return str(clip_path)

        except subprocess.TimeoutExpired:
            print(f"  ✗ Timeout: {url}")
            self._cleanup_temp_files(url_hash)
            return None

        except Exception as e:
            print(f"  ✗ Error: {url} - {e}")
            self._cleanup_temp_files(url_hash)
            return None

    def _sanitize_filename(self, title: str) -> str:
        """Create safe filename from title."""
        # Remove special characters
        safe = re.sub(r'[^\w\s-]', '', title)
        # Replace whitespace with underscore
        safe = re.sub(r'[-\s]+', '_', safe)
        # Limit length
        return safe[:50]

    def _cleanup_temp_files(self, url_hash: str):
        """Remove temporary download files."""
        for temp_file in self.config.CLIPS_DIR.glob(f"temp_{url_hash}.*"):
            try:
                temp_file.unlink()
            except Exception:
                pass


# ============================================================================
# SAMPLING PIPELINE
# ============================================================================

class SamplingPipeline:
    """Main sampling orchestrator."""

    def __init__(self, config: Config):
        self.config = config
        self.sampler = VideoSampler(config)
        self.samples = []  # Successfully sampled films

    def run(self):
        """Run sampling pipeline."""

        # Check if discovery CSV exists
        if not self.config.DISCOVERY_CSV.exists():
            print(f"✗ ERROR: Discovery CSV not found at {self.config.DISCOVERY_CSV}")
            print("  Run CELL_3 first to discover films")
            return

        print("=" * 80)
        print("v7-PremiumVideo: VIDEO SAMPLING PIPELINE")
        print("=" * 80)
        print(f"Samples per category: {self.config.SAMPLES_PER_CATEGORY}")
        print(f"Sample duration: {self.config.SAMPLE_DURATION_SECONDS // 60} minutes")
        print("=" * 80)

        # Load discovery results
        films_by_category = self._load_and_group_films()

        if not films_by_category:
            print("✗ No films found in discovery report")
            return

        print(f"\nFound {len(films_by_category)} categories")
        print(f"Total films: {sum(len(films) for films in films_by_category.values()):,}")

        # Sample top 10 from each category
        for category, films in films_by_category.items():
            print(f"\n{'='*80}")
            print(f"SAMPLING: {category}")
            print(f"{'='*80}")

            # Sort by quality_score (descending)
            films_sorted = sorted(films, key=lambda x: float(x.get('quality_score', 0)), reverse=True)

            # Take top N
            top_films = films_sorted[:self.config.SAMPLES_PER_CATEGORY]

            print(f"Sampling top {len(top_films)} films...")

            # Download samples
            for i, film in enumerate(tqdm(top_films, desc=category), 1):
                clip_path = self.sampler.download_and_sample(film)

                if clip_path:
                    self.samples.append({
                        'category': category,
                        'language': film['language'],
                        'genre': film['genre'],
                        'title': film['title'],
                        'source': film['source'],
                        'source_url': film['url'],
                        'clip_path': clip_path,
                        'quality_tier': film.get('quality_tier', 0),
                        'quality_score': film.get('quality_score', 0),
                        'resolution': film.get('resolution', 'Unknown'),
                        'duration': film.get('duration_seconds', 0),
                    })

            print(f"✓ {category}: {len([s for s in self.samples if s['category'] == category])} samples collected")

        # Save results
        self._save_samples_csv()
        self._print_summary()

    def _load_and_group_films(self) -> Dict[str, List[Dict[str, Any]]]:
        """Load discovery CSV and group by category."""
        films_by_category = {}

        with open(self.config.DISCOVERY_CSV, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)

            for row in reader:
                category = row.get('category', '')
                if not category:
                    continue

                if category not in films_by_category:
                    films_by_category[category] = []

                films_by_category[category].append(row)

        return films_by_category

    def _save_samples_csv(self):
        """Save samples manifest to CSV."""
        self.config.MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)

        with open(self.config.SAMPLES_CSV, 'w', newline='', encoding='utf-8') as f:
            if not self.samples:
                return

            fieldnames = [
                'category', 'language', 'genre', 'title', 'source', 'source_url',
                'clip_path', 'quality_tier', 'quality_score', 'resolution', 'duration'
            ]

            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(self.samples)

        print(f"\n✓ Samples manifest saved: {self.config.SAMPLES_CSV}")

    def _print_summary(self):
        """Print sampling summary."""
        total_samples = len(self.samples)
        total_duration = sum(s.get('duration', 0) for s in self.samples) / 3600

        # Group by language
        languages = {}
        for sample in self.samples:
            lang = sample.get('language', 'Unknown')
            languages[lang] = languages.get(lang, 0) + 1

        # Group by tier
        tiers = {}
        for sample in self.samples:
            tier = sample.get('quality_tier', 0)
            tiers[tier] = tiers.get(tier, 0) + 1

        print("\n" + "=" * 80)
        print("SAMPLING COMPLETE")
        print("=" * 80)
        print(f"Total Samples: {total_samples:,}")
        print(f"Total Sample Duration: {total_samples * 5 / 60:.1f} hours")
        print(f"Source Films Duration: {total_duration:,.1f} hours")
        print(f"\nBy Language:")
        for lang, count in sorted(languages.items(), key=lambda x: x[1], reverse=True)[:10]:
            print(f"  {lang}: {count:,}")
        print(f"\nBy Quality Tier:")
        for tier, count in sorted(tiers.items()):
            print(f"  Tier {tier}: {count:,}")
        print(f"\nClips directory: {self.config.CLIPS_DIR}")
        print(f"Manifest: {self.config.SAMPLES_CSV}")
        print("=" * 80)


# ============================================================================
# ENTRY POINT
# ============================================================================

def main():
    """Main entry point."""
    config = Config()

    # Create directories
    config.CLIPS_DIR.mkdir(parents=True, exist_ok=True)
    config.MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)
    config.CACHE_DIR.mkdir(parents=True, exist_ok=True)

    # Run pipeline
    pipeline = SamplingPipeline(config)
    pipeline.run()


if __name__ == "__main__":
    main()
