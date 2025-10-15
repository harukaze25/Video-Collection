#!/usr/bin/env python3
"""
v7-PremiumVideo: LLM Helpers for Film Discovery
AI-assisted platform discovery and quality assessment using Qwen.
"""

import json
import re
from typing import Dict, List, Optional, Any
from openai import OpenAI


class FilmPlatformDiscovery:
    """Use Qwen to discover regional film streaming platforms."""

    def __init__(self, api_key: str, use_llm: bool = True):
        self.use_llm = use_llm
        self.api_key = api_key

        if use_llm:
            self.client = OpenAI(
                api_key=api_key,
                base_url="https://dashscope-intl.aliyuncs.com/compatible-mode/v1"
            )
            self.model = "qwen-plus"

    def discover_platforms(self, language: str, genre: str, prompt: str) -> List[Dict[str, Any]]:
        """
        Use LLM to discover streaming platforms for language + genre.

        Args:
            language: Language/region (e.g., "Indian_Hindi")
            genre: Genre (e.g., "action")
            prompt: Full discovery prompt from search_params_generator

        Returns:
            List of platform dictionaries
        """
        if not self.use_llm:
            return self._fallback_platforms(language, genre)

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a film research assistant. Return only valid JSON arrays."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=2000
            )

            content = response.choices[0].message.content

            # ✅ FIX: More robust JSON extraction
            platforms = self._extract_json(content, language, genre)

            if platforms and isinstance(platforms, list):
                return platforms
            else:
                print(f"[LLM WARNING] No valid platforms found for {language}/{genre}, using fallback")
                return self._fallback_platforms(language, genre)

        except Exception as e:
            print(f"[LLM ERROR] Platform discovery failed for {language}/{genre}: {e}")
            return self._fallback_platforms(language, genre)

    def _extract_json(self, content: str, language: str, genre: str) -> Optional[List[Dict]]:
        """Robustly extract JSON array from LLM response."""
        # Try 1: Markdown code blocks with json tag
        json_match = re.search(r'```json\s*(.*?)\s*```', content, re.DOTALL | re.IGNORECASE)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except json.JSONDecodeError:
                pass

        # Try 2: Any code blocks
        code_blocks = re.findall(r'```(.*?)```', content, re.DOTALL)
        for block in code_blocks:
            try:
                parsed = json.loads(block.strip())
                if isinstance(parsed, list):
                    return parsed
            except json.JSONDecodeError:
                continue

        # Try 3: Find array pattern [...]
        array_match = re.search(r'\[\s*\{.*?\}\s*\]', content, re.DOTALL)
        if array_match:
            try:
                return json.loads(array_match.group(0))
            except json.JSONDecodeError:
                pass

        # Try 4: Parse entire content as-is
        try:
            parsed = json.loads(content)
            if isinstance(parsed, list):
                return parsed
        except json.JSONDecodeError:
            pass

        # All attempts failed
        print(f"[LLM WARNING] Could not extract JSON for {language}/{genre}")
        print(f"  Raw response preview: {content[:200]}...")
        return None

    def _fallback_platforms(self, language: str, genre: str) -> List[Dict[str, Any]]:
        """Fallback platform list when LLM unavailable."""
        return [
            {
                "platform": "YouTube",
                "url": "https://www.youtube.com",
                "access": "free",
                "content_type": "full_films",
                "estimated_films": 1000,
                "quality_notes": "Mixed quality, many HD uploads",
                "sample_search_query": f"{language} {genre} full movie HD",
                "verified": False
            },
            {
                "platform": "Archive.org",
                "url": "https://archive.org",
                "access": "free",
                "content_type": "public_domain",
                "estimated_films": 500,
                "quality_notes": "Classic films, many restored in HD",
                "sample_search_query": f"{language} {genre} mediatype:movies",
                "verified": False
            }
        ]


class FilmQualityAssessor:
    """Assess film quality using metadata and LLM analysis."""

    def __init__(self, api_key: str, use_llm: bool = True):
        self.use_llm = use_llm
        self.api_key = api_key

        if use_llm:
            self.client = OpenAI(
                api_key=api_key,
                base_url="https://dashscope-intl.aliyuncs.com/compatible-mode/v1"
            )
            self.model = "qwen-plus"

    def assess_quality(self, film_metadata: Dict[str, Any]) -> float:
        """
        Assess film quality score (0-10).

        Args:
            film_metadata: Dict with title, description, resolution, duration, etc.

        Returns:
            Quality score 0-10 (higher = better quality)
        """
        # Start with heuristic score
        heuristic_score = self._heuristic_quality_score(film_metadata)

        # If LLM available and score is borderline (4-7), use LLM for refinement
        if self.use_llm and 4.0 <= heuristic_score <= 7.0:
            try:
                llm_score = self._llm_quality_score(film_metadata)
                # Blend scores (60% heuristic, 40% LLM)
                return heuristic_score * 0.6 + llm_score * 0.4
            except Exception as e:
                print(f"[LLM WARNING] Quality assessment failed: {e}")
                return heuristic_score
        else:
            return heuristic_score

    def _heuristic_quality_score(self, meta: Dict[str, Any]) -> float:
        """Calculate quality score using simple heuristics."""
        score = 5.0  # Base score

        # Resolution bonus
        resolution = meta.get('resolution', '').lower()
        if '2160' in resolution or '4k' in resolution or 'uhd' in resolution:
            score += 2.5
        elif '1080' in resolution or 'fhd' in resolution:
            score += 1.5
        elif '720' in resolution or 'hd' in resolution:
            score += 0.5

        # Duration check (feature length)
        duration = meta.get('duration_seconds', 0)
        if duration >= 5400:  # 90+ minutes
            score += 1.0
        elif duration >= 3600:  # 60+ minutes
            score += 0.5

        # IMDB rating bonus (if available)
        imdb_rating = meta.get('imdb_rating', 0)
        if imdb_rating >= 8.0:
            score += 1.5
        elif imdb_rating >= 7.0:
            score += 1.0
        elif imdb_rating >= 6.0:
            score += 0.5

        # Quality keywords in title/description
        text = f"{meta.get('title', '')} {meta.get('description', '')}".lower()
        quality_keywords = [
            'restored', 'remastered', '4k', 'criterion', 'blu-ray',
            'theatrical', 'award', 'festival', 'hd', 'uhd',
            'cinematography', 'acclaimed', 'classic'
        ]
        keyword_bonus = sum(0.2 for kw in quality_keywords if kw in text)
        score += min(keyword_bonus, 1.5)  # Cap at +1.5

        return min(score, 10.0)

    def _llm_quality_score(self, meta: Dict[str, Any]) -> float:
        """Use LLM to assess quality from metadata."""

        prompt = f"""Assess the film quality based on metadata (score 0-10).

**Film Metadata:**
- Title: {meta.get('title', 'Unknown')}
- Description: {meta.get('description', 'N/A')[:500]}
- Resolution: {meta.get('resolution', 'Unknown')}
- Duration: {meta.get('duration_seconds', 0) // 60} minutes
- IMDB Rating: {meta.get('imdb_rating', 'N/A')}
- Views/Votes: {meta.get('imdb_votes', meta.get('views', 'N/A'))}

**Quality Criteria:**
1. Production quality (cinematography, lighting, composition)
2. Resolution and technical quality
3. Content indicators (awards, acclaim, restoration)
4. Duration appropriateness

**Output:** Single number 0-10, nothing else.
- 8-10: Premium quality (Oscar-level, restored classics, acclaimed)
- 6-8: Good quality (solid production values, HD)
- 4-6: Acceptable quality (decent production, watchable)
- 0-4: Low quality (poor production, low-res)

Score:"""

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are a film quality analyst. Return only a single number 0-10."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=10
        )

        content = response.choices[0].message.content.strip()

        # Extract number
        match = re.search(r'(\d+\.?\d*)', content)
        if match:
            return float(match.group(1))
        else:
            return 5.0  # Default to middle score


# ============================================================================
# TESTING
# ============================================================================

if __name__ == "__main__":
    print("=" * 70)
    print("Testing Qwen Film Discovery Helpers")
    print("=" * 70)

    # Test API key
    API_KEY = "sk-956e36ba254f4818bd7f7b6d8eaece60"

    # Test platform discovery
    print("\n[TEST 1] Platform Discovery")
    print("-" * 70)

    discoverer = FilmPlatformDiscovery(api_key=API_KEY, use_llm=True)

    test_prompt = """Find streaming platforms with Indian Hindi action films.
Return JSON array with platform name, url, access type, and quality notes."""

    platforms = discoverer.discover_platforms("Indian_Hindi", "action", test_prompt)
    print(f"Found {len(platforms)} platforms:")
    for p in platforms[:3]:
        print(f"  - {p.get('platform')}: {p.get('url')}")

    # Test quality assessment
    print("\n[TEST 2] Quality Assessment")
    print("-" * 70)

    assessor = FilmQualityAssessor(api_key=API_KEY, use_llm=True)

    test_film = {
        "title": "Sholay (1975) - Restored 4K",
        "description": "Classic Indian action film, restored in 4K. Acclaimed cinematography.",
        "resolution": "2160p",
        "duration_seconds": 10800,  # 3 hours
        "imdb_rating": 8.2,
        "imdb_votes": 50000
    }

    score = assessor.assess_quality(test_film)
    print(f"Quality Score: {score:.1f}/10")

    print("\n" + "=" * 70)
    print("✓ All tests completed")
    print("=" * 70)
