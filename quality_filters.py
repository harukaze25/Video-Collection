#!/usr/bin/env python3
"""
v7-PremiumVideo: Quality Filters with Tier Fallback System
Three-tier filtering system: Quality over popularity, with flexible fallbacks.
"""

from typing import Dict, Any, Optional
import re


class QualityTierSystem:
    """
    Three-tier quality filtering system with fallbacks.

    Tier 1 (Preferred): IMDB 7.5+, 5K votes, HD/4K, premium signals
    Tier 2 (Acceptable): IMDB 5.0+, 1K votes, HD, good production
    Tier 3 (Quality-only): Any HD/4K with visual quality, ignore ratings
    """

    def __init__(self):
        # Tier 1: Preferred criteria
        self.tier1_imdb_min = 7.5
        self.tier1_votes_min = 5000
        self.tier1_resolutions = ['2160p', '4K', 'UHD', '1080p']

        # Tier 2: Acceptable criteria
        self.tier2_imdb_min = 5.0
        self.tier2_votes_min = 1000
        self.tier2_resolutions = ['1080p', '720p', 'HD']

        # Tier 3: Quality-only (no rating requirements)
        self.tier3_resolutions = ['2160p', '4K', 'UHD', '1080p', '720p', 'HD']

        # Universal requirements (all tiers)
        self.min_duration_seconds = 3600  # 60 minutes minimum (feature-length)

    def filter_film(self, metadata: Dict[str, Any], target_tier: int = 1) -> Dict[str, Any]:
        """
        Filter film through tier system.

        Args:
            metadata: Film metadata dict
            target_tier: Start filtering at this tier (1, 2, or 3)

        Returns:
            Dict with: {"pass": bool, "tier": int, "reason": str, "score": float}
        """

        # Check duration first (universal requirement)
        duration = metadata.get('duration_seconds', 0)
        if duration < self.min_duration_seconds:
            return {
                "pass": False,
                "tier": 0,
                "reason": f"Duration too short: {duration//60}min (need ≥60min)",
                "score": 0.0
            }

        # Try Tier 1 if requested
        if target_tier <= 1:
            tier1_result = self._check_tier1(metadata)
            if tier1_result["pass"]:
                return tier1_result

        # Fallback to Tier 2
        if target_tier <= 2:
            tier2_result = self._check_tier2(metadata)
            if tier2_result["pass"]:
                return tier2_result

        # Final fallback to Tier 3 (quality-only)
        tier3_result = self._check_tier3(metadata)
        return tier3_result

    def _check_tier1(self, meta: Dict[str, Any]) -> Dict[str, Any]:
        """Tier 1: Premium quality (IMDB 7.5+, 5K votes, HD/4K)"""

        imdb_rating = meta.get('imdb_rating', 0)
        imdb_votes = meta.get('imdb_votes', 0)
        resolution = meta.get('resolution', '')

        # Check IMDB criteria
        if imdb_rating < self.tier1_imdb_min:
            return {"pass": False, "tier": 0, "reason": f"IMDB rating {imdb_rating} < {self.tier1_imdb_min}", "score": 0}

        if imdb_votes < self.tier1_votes_min:
            return {"pass": False, "tier": 0, "reason": f"IMDB votes {imdb_votes} < {self.tier1_votes_min}", "score": 0}

        # Check resolution
        if not self._matches_resolution(resolution, self.tier1_resolutions):
            return {"pass": False, "tier": 0, "reason": f"Resolution {resolution} not in Tier 1", "score": 0}

        # Calculate quality score
        score = self._calculate_score(meta, tier=1)

        return {
            "pass": True,
            "tier": 1,
            "reason": "Tier 1 (Premium): High IMDB, votes, resolution",
            "score": score
        }

    def _check_tier2(self, meta: Dict[str, Any]) -> Dict[str, Any]:
        """Tier 2: Good quality (IMDB 5.0+, 1K votes, HD)"""

        imdb_rating = meta.get('imdb_rating', 0)
        imdb_votes = meta.get('imdb_votes', 0)
        resolution = meta.get('resolution', '')

        # Check IMDB criteria (more lenient)
        if imdb_rating and imdb_rating < self.tier2_imdb_min:
            return {"pass": False, "tier": 0, "reason": f"IMDB rating {imdb_rating} < {self.tier2_imdb_min}", "score": 0}

        if imdb_votes and imdb_votes < self.tier2_votes_min:
            return {"pass": False, "tier": 0, "reason": f"IMDB votes {imdb_votes} < {self.tier2_votes_min}", "score": 0}

        # Check resolution
        if not self._matches_resolution(resolution, self.tier2_resolutions):
            return {"pass": False, "tier": 0, "reason": f"Resolution {resolution} not in Tier 2", "score": 0}

        # Calculate quality score
        score = self._calculate_score(meta, tier=2)

        return {
            "pass": True,
            "tier": 2,
            "reason": "Tier 2 (Good): Acceptable IMDB, votes, HD",
            "score": score
        }

    def _check_tier3(self, meta: Dict[str, Any]) -> Dict[str, Any]:
        """Tier 3: Quality-only fallback (HD/4K required, ignore ratings)"""

        resolution = meta.get('resolution', '')

        # Only check resolution (ignore IMDB entirely)
        if not self._matches_resolution(resolution, self.tier3_resolutions):
            return {
                "pass": False,
                "tier": 0,
                "reason": f"Resolution {resolution} not HD/4K (Tier 3 requires HD minimum)",
                "score": 0
            }

        # Check for visual quality signals in metadata
        quality_score = self._calculate_score(meta, tier=3)

        if quality_score < 3.0:
            return {
                "pass": False,
                "tier": 0,
                "reason": "Tier 3: Visual quality signals too low",
                "score": quality_score
            }

        return {
            "pass": True,
            "tier": 3,
            "reason": "Tier 3 (Quality-only): HD/4K with visual quality signals",
            "score": quality_score
        }

    def _matches_resolution(self, resolution: str, allowed: list) -> bool:
        """Check if resolution matches any in allowed list."""
        resolution_lower = resolution.lower()
        return any(allowed_res.lower() in resolution_lower for allowed_res in allowed)

    def _calculate_score(self, meta: Dict[str, Any], tier: int) -> float:
        """Calculate overall quality score (0-10)."""

        score = 5.0  # Base score

        # Resolution bonus
        resolution = meta.get('resolution', '').lower()
        if '2160' in resolution or '4k' in resolution or 'uhd' in resolution:
            score += 2.0
        elif '1080' in resolution:
            score += 1.5
        elif '720' in resolution or 'hd' in resolution:
            score += 0.5

        # IMDB bonus (if available)
        imdb_rating = meta.get('imdb_rating', 0)
        if imdb_rating >= 8.0:
            score += 2.0
        elif imdb_rating >= 7.0:
            score += 1.0
        elif imdb_rating >= 6.0:
            score += 0.5

        # Duration bonus (longer = more content)
        duration = meta.get('duration_seconds', 0)
        if duration >= 7200:  # 2+ hours
            score += 0.5

        # Quality keywords bonus
        text = f"{meta.get('title', '')} {meta.get('description', '')}".lower()
        quality_keywords = [
            'restored', 'remastered', '4k', 'criterion', 'blu-ray',
            'theatrical', 'award', 'festival', 'acclaimed', 'classic',
            'cinematography', 'masterpiece', 'hd'
        ]
        keyword_count = sum(1 for kw in quality_keywords if kw in text)
        score += min(keyword_count * 0.3, 2.0)  # Cap at +2.0

        # Tier penalty (encourage higher tiers)
        if tier == 2:
            score -= 0.5
        elif tier == 3:
            score -= 1.0

        return min(max(score, 0.0), 10.0)  # Clamp to 0-10


class ResolutionDetector:
    """Detect video resolution from metadata."""

    @staticmethod
    def detect_resolution(metadata: Dict[str, Any]) -> str:
        """
        Detect resolution from yt-dlp metadata.

        Returns: String like "1080p", "720p", "4K", "Unknown"
        """

        # Check explicit resolution field
        if 'resolution' in metadata and metadata['resolution']:
            return metadata['resolution']

        # Check height (more reliable)
        height = metadata.get('height', 0)
        if height >= 2160:
            return "4K (2160p)"
        elif height >= 1440:
            return "2K (1440p)"
        elif height >= 1080:
            return "1080p"
        elif height >= 720:
            return "720p"
        elif height >= 480:
            return "480p"

        # Check format string
        format_str = metadata.get('format', '').lower()
        if '2160' in format_str or '4k' in format_str:
            return "4K (2160p)"
        elif '1080' in format_str:
            return "1080p"
        elif '720' in format_str:
            return "720p"

        # Check format_note
        format_note = metadata.get('format_note', '').lower()
        if 'uhd' in format_note or '4k' in format_note:
            return "4K"
        elif '1080' in format_note:
            return "1080p"
        elif '720' in format_note:
            return "720p"

        return "Unknown"


# ============================================================================
# TESTING
# ============================================================================

if __name__ == "__main__":
    print("=" * 70)
    print("Testing Quality Tier System")
    print("=" * 70)

    tier_system = QualityTierSystem()

    # Test Case 1: Premium film (Tier 1)
    print("\n[TEST 1] Premium Film (should pass Tier 1)")
    film1 = {
        "title": "Parasite (2019) - 4K Restoration",
        "description": "Oscar-winning Korean thriller, restored in 4K",
        "duration_seconds": 7920,  # 132 minutes
        "imdb_rating": 8.5,
        "imdb_votes": 800000,
        "resolution": "2160p"
    }
    result1 = tier_system.filter_film(film1, target_tier=1)
    print(f"  Pass: {result1['pass']}")
    print(f"  Tier: {result1['tier']}")
    print(f"  Reason: {result1['reason']}")
    print(f"  Score: {result1['score']:.1f}/10")

    # Test Case 2: Good film (Tier 2)
    print("\n[TEST 2] Good Film (should pass Tier 2)")
    film2 = {
        "title": "Indian Action Movie (2020)",
        "description": "Bollywood action film, HD quality",
        "duration_seconds": 6000,  # 100 minutes
        "imdb_rating": 6.2,
        "imdb_votes": 2500,
        "resolution": "1080p"
    }
    result2 = tier_system.filter_film(film2, target_tier=1)
    print(f"  Pass: {result2['pass']}")
    print(f"  Tier: {result2['tier']}")
    print(f"  Reason: {result2['reason']}")
    print(f"  Score: {result2['score']:.1f}/10")

    # Test Case 3: Quality-only (Tier 3)
    print("\n[TEST 3] Quality-only Film (should pass Tier 3)")
    film3 = {
        "title": "Obscure HD Film (2015)",
        "description": "Independent film, excellent cinematography, 4K",
        "duration_seconds": 5400,  # 90 minutes
        "imdb_rating": 0,  # No IMDB rating
        "imdb_votes": 0,
        "resolution": "4K"
    }
    result3 = tier_system.filter_film(film3, target_tier=1)
    print(f"  Pass: {result3['pass']}")
    print(f"  Tier: {result3['tier']}")
    print(f"  Reason: {result3['reason']}")
    print(f"  Score: {result3['score']:.1f}/10")

    # Test Case 4: Fail (too short)
    print("\n[TEST 4] Short Film (should fail - duration)")
    film4 = {
        "title": "Short Film",
        "description": "Great quality but only 30 minutes",
        "duration_seconds": 1800,  # 30 minutes
        "imdb_rating": 8.0,
        "imdb_votes": 10000,
        "resolution": "4K"
    }
    result4 = tier_system.filter_film(film4, target_tier=1)
    print(f"  Pass: {result4['pass']}")
    print(f"  Tier: {result4['tier']}")
    print(f"  Reason: {result4['reason']}")

    # Test Case 5: Fail (low resolution)
    print("\n[TEST 5] Low Resolution (should fail)")
    film5 = {
        "title": "Old Film (480p)",
        "description": "Classic film but only 480p available",
        "duration_seconds": 7200,
        "imdb_rating": 8.0,
        "imdb_votes": 50000,
        "resolution": "480p"
    }
    result5 = tier_system.filter_film(film5, target_tier=1)
    print(f"  Pass: {result5['pass']}")
    print(f"  Tier: {result5['tier']}")
    print(f"  Reason: {result5['reason']}")

    print("\n" + "=" * 70)
    print("✓ All tests completed")
    print("=" * 70)
