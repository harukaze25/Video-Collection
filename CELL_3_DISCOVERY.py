#!/usr/bin/env python3
"""
v7-PremiumVideo: CELL 3 - Film Discovery Pipeline
Discover premium films across YouTube, Archive.org, and AI-found platforms.
Target: 10,000+ hours of film metadata across 50 languages × 20 genres.
"""

import os
import json
import subprocess
import time
import csv
from pathlib import Path
from typing import Dict, List, Optional, Any
import requests
from tqdm import tqdm

# Import helpers
try:
    from llm_helpers_film import FilmPlatformDiscovery, FilmQualityAssessor
    from quality_filters import QualityTierSystem, ResolutionDetector
    LLM_AVAILABLE = True
except ImportError:
    LLM_AVAILABLE = False
    print("[WARNING] Helper modules not found. LLM features disabled.")

# Google Sheets (optional)
try:
    import gspread
    from google.colab import auth
    from oauth2client.client import GoogleCredentials
    SHEETS_AVAILABLE = True
except ImportError:
    SHEETS_AVAILABLE = False

# TMDB API
try:
    import tmdbsimple as tmdb
    TMDB_AVAILABLE = True
except ImportError:
    TMDB_AVAILABLE = False
    print("[INFO] TMDB not available. IMDB validation disabled.")


# ============================================================================
# CONFIGURATION
# ============================================================================

class Config:
    """Discovery configuration."""

    # Paths
    WORKING_DIR = Path.cwd()
    SEARCH_PARAMS_FILE = WORKING_DIR / "film_search_params.json"

    # Check for Colab environment
    OUTPUT_BASE = Path(os.getenv("OUTPUT_BASE", str(WORKING_DIR / "output")))
    METADATA_DIR = OUTPUT_BASE / "metadata"
    CACHE_DIR = OUTPUT_BASE / "cache"
    MANIFESTS_DIR = OUTPUT_BASE / "manifests"

    STATE_FILE = CACHE_DIR / "seen_films.json"
    DISCOVERY_CSV = MANIFESTS_DIR / "discovery_report.csv"

    # API Keys
    QWEN_API_KEY = os.getenv("QWEN_API_KEY", "sk-956e36ba254f4818bd7f7b6d8eaece60")
    TMDB_API_KEY = os.getenv("TMDB_API_KEY", "")  # User provides

    # Discovery quotas per category (language × genre)
    FILMS_TO_FIND = 100          # Target films per category
    YOUTUBE_QUERIES_MAX = 30     # Max YouTube queries per category
    ARCHIVE_QUERIES_MAX = 15     # Max Archive queries per category

    # Quality filters
    USE_LLM = int(os.getenv("USE_LLM", "1"))  # 0=disabled, 1=enabled

    # Rate limiting
    YOUTUBE_DELAY = 2.0
    ARCHIVE_DELAY = 1.5
    TMDB_DELAY = 0.3  # 40 req/10sec = ~0.25s per request

    # Google Sheets
    GOOGLE_SHEET_NAME = "v7_PremiumVideo_Discovery"


# ============================================================================
# STATE MANAGEMENT
# ============================================================================

class StateManager:
    """Track seen films for resume capability."""

    def __init__(self, state_file: Path):
        self.state_file = state_file
        self.seen: Dict[str, set] = {}  # {category: {url1, url2, ...}}
        self.load()

    def load(self):
        """Load state from disk."""
        if self.state_file.exists():
            with open(self.state_file, 'r') as f:
                data = json.load(f)
                self.seen = {k: set(v) for k, v in data.items()}
        else:
            self.seen = {}

    def save(self):
        """Save state to disk."""
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.state_file, 'w') as f:
            data = {k: list(v) for k, v in self.seen.items()}
            json.dump(data, f, indent=2)

    def is_seen(self, category: str, url: str) -> bool:
        """Check if URL seen for category."""
        return url in self.seen.get(category, set())

    def mark_seen(self, category: str, url: str):
        """Mark URL as seen."""
        if category not in self.seen:
            self.seen[category] = set()
        self.seen[category].add(url)


# ============================================================================
# DISCOVERY ENGINES
# ============================================================================

class YouTubeDiscovery:
    """Discover films on YouTube via yt-dlp."""

    def __init__(self, config: Config, state: StateManager, quality_filter: QualityTierSystem):
        self.config = config
        self.state = state
        self.quality = quality_filter

    def search(self, category: str, query: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Search YouTube for films."""
        results = []

        search_url = f"ytsearch{limit}:{query}"
        cmd = [
            "yt-dlp",
            "--dump-json",
            "--no-warnings",
            "--skip-download",
            search_url
        ]

        try:
            output = subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL, timeout=60)
            for line in output.strip().split('\n'):
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    film = self._process_video(category, data)
                    if film:
                        results.append(film)
                except json.JSONDecodeError:
                    continue
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
            print(f"[YT ERROR] Search failed for '{query}': {e}")

        return results

    def _process_video(self, category: str, data: Dict) -> Optional[Dict[str, Any]]:
        """Process and filter YouTube video."""
        url = data.get('webpage_url', '')

        # Skip if seen
        if self.state.is_seen(category, url):
            return None

        # Extract metadata
        duration = data.get('duration', 0)
        resolution = ResolutionDetector.detect_resolution(data)

        film = {
            'source': 'youtube',
            'url': url,
            'title': data.get('title', ''),
            'description': data.get('description', '')[:500],
            'duration_seconds': duration,
            'resolution': resolution,
            'channel': data.get('channel', ''),
            'views': data.get('view_count', 0),
            'upload_date': data.get('upload_date', ''),
            'imdb_rating': 0,  # Will be filled by TMDB if available
            'imdb_votes': 0,
        }

        # Apply quality filter
        filter_result = self.quality.filter_film(film, target_tier=1)

        if filter_result['pass']:
            film['quality_tier'] = filter_result['tier']
            film['quality_score'] = filter_result['score']

            # ✅ FIX: Mark as seen immediately to prevent duplicates within same run
            self.state.mark_seen(category, url)

            return film
        else:
            return None


class ArchiveDiscovery:
    """Discover films on Archive.org."""

    def __init__(self, config: Config, state: StateManager, quality_filter: QualityTierSystem):
        self.config = config
        self.state = state
        self.quality = quality_filter
        self.api_base = "https://archive.org/advancedsearch.php"

    def search(self, category: str, query: str, limit: int = 100) -> List[Dict[str, Any]]:
        """Search Archive.org for films."""
        results = []

        params = {
            'q': query,
            'fl[]': ['identifier', 'title', 'description', 'length', 'downloads', 'format'],
            'rows': limit,
            'page': 1,
            'output': 'json'
        }

        try:
            response = requests.get(self.api_base, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()

            for doc in data.get('response', {}).get('docs', []):
                film = self._process_item(category, doc)
                if film:
                    results.append(film)

        except requests.RequestException as e:
            print(f"[ARCHIVE ERROR] Search failed for '{query}': {e}")

        return results

    def _process_item(self, category: str, doc: Dict) -> Optional[Dict[str, Any]]:
        """Process and filter Archive.org item."""
        identifier = doc.get('identifier', '')
        url = f"https://archive.org/details/{identifier}"

        # Skip if seen
        if self.state.is_seen(category, url):
            return None

        # Parse duration
        duration_str = doc.get('length', '0')
        try:
            if ':' in str(duration_str):
                parts = str(duration_str).split(':')
                duration = sum(int(x) * 60**i for i, x in enumerate(reversed(parts)))
            else:
                duration = float(duration_str)
        except (ValueError, AttributeError):
            duration = 0

        # Detect resolution from format
        formats = doc.get('format', [])
        if isinstance(formats, str):
            formats = [formats]
        resolution = self._detect_resolution_from_formats(formats)

        film = {
            'source': 'archive',
            'url': url,
            'title': doc.get('title', ''),
            'description': doc.get('description', '')[:500] if doc.get('description') else '',
            'duration_seconds': duration,
            'resolution': resolution,
            'downloads': doc.get('downloads', 0),
            'identifier': identifier,
            'imdb_rating': 0,
            'imdb_votes': 0,
        }

        # Apply quality filter
        filter_result = self.quality.filter_film(film, target_tier=1)

        if filter_result['pass']:
            film['quality_tier'] = filter_result['tier']
            film['quality_score'] = filter_result['score']

            # ✅ FIX: Mark as seen immediately to prevent duplicates within same run
            self.state.mark_seen(category, url)

            return film
        else:
            return None

    def _detect_resolution_from_formats(self, formats: List[str]) -> str:
        """Detect resolution from format list."""
        formats_str = ' '.join(formats).lower()

        if '4k' in formats_str or '2160' in formats_str:
            return "4K"
        elif '1080' in formats_str or 'hd' in formats_str:
            return "1080p"
        elif '720' in formats_str:
            return "720p"
        else:
            # ✅ FIX: Return "Unknown" instead of assuming "HD" to fail quality filters
            return "Unknown"


# ============================================================================
# MAIN PIPELINE
# ============================================================================

class DiscoveryPipeline:
    """Main film discovery orchestrator."""

    def __init__(self, config: Config):
        self.config = config
        self.state = StateManager(config.STATE_FILE)
        self.quality = QualityTierSystem()

        # Initialize discovery engines
        self.youtube = YouTubeDiscovery(config, self.state, self.quality)
        self.archive = ArchiveDiscovery(config, self.state, self.quality)

        # Initialize LLM helpers
        if config.USE_LLM and LLM_AVAILABLE:
            self.platform_discovery = FilmPlatformDiscovery(config.QWEN_API_KEY, use_llm=True)
            print("[LLM] Qwen platform discovery enabled")
        else:
            self.platform_discovery = None

        # Results
        self.all_films = []  # All discovered films

    def run(self, languages: List[str] = None, genres: List[str] = None):
        """Run discovery pipeline."""

        # Load search params
        with open(self.config.SEARCH_PARAMS_FILE, 'r', encoding='utf-8') as f:
            search_params = json.load(f)

        # Filter if specified
        if languages:
            search_params = {k: v for k, v in search_params.items() if k in languages}
        if genres:
            for lang in search_params:
                search_params[lang] = {k: v for k, v in search_params[lang].items() if k in genres}

        total_categories = sum(len(genres_dict) for genres_dict in search_params.values())

        print("=" * 80)
        print("v7-PremiumVideo: FILM DISCOVERY PIPELINE")
        print("=" * 80)
        print(f"Languages: {len(search_params)}")
        print(f"Total Categories: {total_categories}")
        print(f"Target per category: {self.config.FILMS_TO_FIND} films")
        print(f"LLM Enabled: {self.config.USE_LLM}")
        print("=" * 80)

        # Process each language × genre combination
        for language, genres_dict in search_params.items():
            for genre, queries in genres_dict.items():
                category = f"{language}_{genre}"

                print(f"\n{'='*80}")
                print(f"PROCESSING: {category}")
                print(f"{'='*80}")

                category_films = []

                # YouTube discovery
                print(f"\n[YOUTUBE] Searching {len(queries['youtube'])} queries...")
                for i, query in enumerate(queries['youtube'][:self.config.YOUTUBE_QUERIES_MAX], 1):
                    if len(category_films) >= self.config.FILMS_TO_FIND:
                        break

                    print(f"  [{i}] {query}")
                    results = self.youtube.search(category, query, limit=10)
                    category_films.extend(results)
                    time.sleep(self.config.YOUTUBE_DELAY)

                # Archive.org discovery
                print(f"\n[ARCHIVE] Searching {len(queries['archive'])} queries...")
                for i, query in enumerate(queries['archive'][:self.config.ARCHIVE_QUERIES_MAX], 1):
                    if len(category_films) >= self.config.FILMS_TO_FIND:
                        break

                    print(f"  [{i}] {query}")
                    results = self.archive.search(category, query, limit=20)
                    category_films.extend(results)
                    time.sleep(self.config.ARCHIVE_DELAY)

                # AI platform discovery (optional)
                if self.platform_discovery:
                    print(f"\n[AI] Discovering additional platforms...")
                    ai_prompt = queries['ai_discovery']['prompt']
                    platforms = self.platform_discovery.discover_platforms(language, genre, ai_prompt)
                    print(f"  Found {len(platforms)} platforms (not yet scraped)")

                # ✅ FIX: mark_seen now called in discovery methods, just add metadata here
                for film in category_films:
                    film['category'] = category
                    film['language'] = language
                    film['genre'] = genre

                self.all_films.extend(category_films)

                print(f"\n✓ {category}: {len(category_films)} films discovered")

        # Save results
        self._save_discovery_csv()
        self._export_to_sheets()
        self.state.save()

        # Print summary
        self._print_summary()

    def _save_discovery_csv(self):
        """Save discovery report to CSV."""
        self.config.MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)

        with open(self.config.DISCOVERY_CSV, 'w', newline='', encoding='utf-8') as f:
            if not self.all_films:
                return

            fieldnames = [
                'category', 'language', 'genre', 'source', 'title', 'url',
                'duration_seconds', 'resolution', 'quality_tier', 'quality_score',
                'imdb_rating', 'imdb_votes', 'views', 'channel', 'description'
            ]

            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

            for film in self.all_films:
                row = {k: film.get(k, '') for k in fieldnames}
                writer.writerow(row)

        print(f"\n✓ Discovery CSV saved: {self.config.DISCOVERY_CSV}")

    def _export_to_sheets(self):
        """Export to Google Sheets in batches to avoid JSON size limits."""
        if not SHEETS_AVAILABLE:
            print("[INFO] Google Sheets not available. Skipping.")
            return

        try:
            print("\n[SHEETS] Authenticating...")
            auth.authenticate_user()
            gc = gspread.authorize(GoogleCredentials.get_application_default())

            print(f"[SHEETS] Creating spreadsheet: {self.config.GOOGLE_SHEET_NAME}")
            sh = gc.create(self.config.GOOGLE_SHEET_NAME)

            # Write data in batches
            ws = sh.get_worksheet(0)
            ws.update_title("Discovery Report")

            if self.all_films:
                headers = ['category', 'language', 'genre', 'source', 'title', 'url',
                          'duration_seconds', 'resolution', 'quality_tier', 'quality_score']

                # Write headers first
                ws.update('A1', [headers])

                # Write data in batches of 500 rows to avoid size limits
                batch_size = 500
                total_films = min(len(self.all_films), 10000)  # Sheets row limit

                for i in range(0, total_films, batch_size):
                    batch = self.all_films[i:i+batch_size]
                    # Truncate long values to prevent JSON issues
                    rows = [[str(film.get(h, ''))[:300] for h in headers] for film in batch]
                    start_row = i + 2  # +2 for 1-indexed + header row

                    ws.update(f'A{start_row}', rows)
                    print(f"  Wrote rows {start_row}-{start_row + len(rows) - 1}")

            # ✅ FIX: Use None instead of empty string for public sharing
            try:
                sh.share(None, perm_type='anyone', role='reader')
                print(f"\n✅ Google Sheet created and shared publicly!")
            except Exception as share_err:
                print(f"\n✅ Google Sheet created (sharing skipped: {share_err})")

            print(f"   🔗 {sh.url}")

        except Exception as e:
            print(f"[SHEETS ERROR] {e}")
            print("   CSV backup available at manifests/discovery_report.csv")

    def _print_summary(self):
        """Print discovery summary."""
        total_films = len(self.all_films)
        total_hours = sum(f.get('duration_seconds', 0) for f in self.all_films) / 3600

        # Group by source
        sources = {}
        for film in self.all_films:
            src = film.get('source', 'unknown')
            sources[src] = sources.get(src, 0) + 1

        # Group by tier
        tiers = {}
        for film in self.all_films:
            tier = film.get('quality_tier', 0)
            tiers[tier] = tiers.get(tier, 0) + 1

        print("\n" + "=" * 80)
        print("DISCOVERY COMPLETE")
        print("=" * 80)
        print(f"Total Films Found: {total_films:,}")
        print(f"Total Duration: {total_hours:,.1f} hours")
        print(f"\nBy Source:")
        for src, count in sources.items():
            print(f"  {src}: {count:,}")
        print(f"\nBy Quality Tier:")
        for tier, count in sorted(tiers.items()):
            print(f"  Tier {tier}: {count:,}")
        print(f"\nOutput: {self.config.DISCOVERY_CSV}")
        print("=" * 80)


# ============================================================================
# ENTRY POINT
# ============================================================================

def main():
    """Main entry point."""
    config = Config()

    # Create directories
    config.METADATA_DIR.mkdir(parents=True, exist_ok=True)
    config.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    config.MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)

    # Check for search params
    if not config.SEARCH_PARAMS_FILE.exists():
        print(f"✗ ERROR: Search params not found at {config.SEARCH_PARAMS_FILE}")
        print("  Run: python search_params_generator.py")
        return

    # Initialize and run
    pipeline = DiscoveryPipeline(config)

    # Run for all languages/genres (or specify subset)
    # pipeline.run(languages=["Indian_Hindi", "Korean"], genres=["action", "sci_fi"])
    pipeline.run()  # All


if __name__ == "__main__":
    main()
