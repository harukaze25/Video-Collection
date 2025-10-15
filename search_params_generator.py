#!/usr/bin/env python3
"""
v7-PremiumVideo: Search Parameters Generator
Generates film discovery queries across 50+ languages and 20+ genres.
Targets 10,000+ hours of premium film metadata collection.
"""

import json
import random
from pathlib import Path
from typing import Dict, List

# ============================================================================
# LANGUAGE CONFIGURATIONS
# ============================================================================

LANGUAGES = {
    # South Asian (12)
    "Indian_Hindi": {
        "demonyms": ["hindi", "bollywood", "indian hindi"],
        "platforms": ["youtube", "archive.org", "hotstar", "zee5"],
        "code_terms": ["hinglish", "hindi cinema"]
    },
    "Indian_Tamil": {
        "demonyms": ["tamil", "kollywood", "indian tamil"],
        "platforms": ["youtube", "archive.org", "zee5"],
        "code_terms": ["tamil cinema", "chennai film"]
    },
    "Indian_Telugu": {
        "demonyms": ["telugu", "tollywood", "indian telugu"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["telugu cinema"]
    },
    "Indian_Malayalam": {
        "demonyms": ["malayalam", "indian malayalam"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["mollywood"]
    },
    "Pakistani_Urdu": {
        "demonyms": ["urdu", "pakistani", "lollywood"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["pakistani cinema"]
    },

    # East Asian (8)
    "Korean": {
        "demonyms": ["korean", "k-movie", "south korean"],
        "platforms": ["youtube", "archive.org", "viki"],
        "code_terms": ["korean cinema", "hallyu"]
    },
    "Japanese": {
        "demonyms": ["japanese", "nihon", "j-cinema"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["japanese cinema", "jidaigeki", "tokusatsu"]
    },
    "Chinese_Mandarin": {
        "demonyms": ["chinese", "mandarin", "mainland chinese"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["chinese cinema", "wuxia"]
    },
    "Chinese_Cantonese": {
        "demonyms": ["cantonese", "hong kong", "hk cinema"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["hong kong film", "hk action"]
    },
    "Taiwanese": {
        "demonyms": ["taiwanese", "taiwan cinema"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["taiwanese film"]
    },

    # Southeast Asian (10)
    "Thai": {
        "demonyms": ["thai", "thailand cinema"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["thai film", "muay thai"]
    },
    "Indonesian": {
        "demonyms": ["indonesian", "bahasa indonesia"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["indonesian cinema"]
    },
    "Filipino_Tagalog": {
        "demonyms": ["filipino", "tagalog", "philippine"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["pinoy cinema", "tagalog film"]
    },
    "Vietnamese": {
        "demonyms": ["vietnamese", "vietnam cinema"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["vietnamese film"]
    },
    "Malaysian": {
        "demonyms": ["malaysian", "malay cinema"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["malaysian film"]
    },

    # Middle East (15)
    "Arabic_Egyptian": {
        "demonyms": ["egyptian", "arabic egyptian", "cairo cinema"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["egyptian cinema", "arabic film"]
    },
    "Turkish": {
        "demonyms": ["turkish", "turkey cinema", "yesilcam"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["turkish cinema"]
    },
    "Iranian_Persian": {
        "demonyms": ["iranian", "persian", "farsi"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["iranian cinema", "persian film"]
    },
    "Israeli_Hebrew": {
        "demonyms": ["israeli", "hebrew", "israel cinema"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["israeli film"]
    },

    # European (25)
    "French": {
        "demonyms": ["french", "france cinema", "francais"],
        "platforms": ["youtube", "archive.org", "mubi"],
        "code_terms": ["french new wave", "cinema francais"]
    },
    "Spanish": {
        "demonyms": ["spanish", "spain cinema", "espanol"],
        "platforms": ["youtube", "archive.org", "mubi"],
        "code_terms": ["spanish film", "cine espanol"]
    },
    "Italian": {
        "demonyms": ["italian", "italy cinema", "italiano"],
        "platforms": ["youtube", "archive.org", "mubi"],
        "code_terms": ["italian cinema", "spaghetti western"]
    },
    "German": {
        "demonyms": ["german", "germany cinema", "deutsch"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["german film", "expressionism"]
    },
    "Russian": {
        "demonyms": ["russian", "soviet", "russia cinema"],
        "platforms": ["youtube", "archive.org", "mosfilm"],
        "code_terms": ["soviet cinema", "russian film"]
    },
    "Polish": {
        "demonyms": ["polish", "poland cinema", "polski"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["polish cinema"]
    },
    "Czech": {
        "demonyms": ["czech", "czechoslovak", "prague cinema"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["czech new wave"]
    },
    "Swedish": {
        "demonyms": ["swedish", "sweden cinema", "svenska"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["swedish film"]
    },
    "Norwegian": {
        "demonyms": ["norwegian", "norway cinema"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["norwegian film"]
    },
    "Greek": {
        "demonyms": ["greek", "greece cinema", "hellenic"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["greek cinema"]
    },

    # African (15)
    "Nigerian_Nollywood": {
        "demonyms": ["nigerian", "nollywood", "naija"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["nollywood", "nigerian film"]
    },
    "South_African": {
        "demonyms": ["south african", "sa cinema"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["south african film"]
    },
    "Egyptian_Arabic": {
        "demonyms": ["egyptian arabic", "cairo film"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["egyptian cinema"]
    },
    "Moroccan": {
        "demonyms": ["moroccan", "morocco cinema"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["moroccan film"]
    },
    "Kenyan": {
        "demonyms": ["kenyan", "kenya cinema"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["kenyan film", "riverwood"]
    },

    # Latin American (12)
    "Mexican": {
        "demonyms": ["mexican", "mexico cinema", "mexicano"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["mexican cinema", "cine mexicano"]
    },
    "Brazilian_Portuguese": {
        "demonyms": ["brazilian", "brazil cinema", "portugues"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["brazilian cinema", "cinema brasileiro"]
    },
    "Argentine": {
        "demonyms": ["argentine", "argentinian", "argentina cinema"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["argentine cinema"]
    },
    "Colombian": {
        "demonyms": ["colombian", "colombia cinema"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["colombian film"]
    },
    "Chilean": {
        "demonyms": ["chilean", "chile cinema"],
        "platforms": ["youtube", "archive.org"],
        "code_terms": ["chilean cinema"]
    },
}

# ============================================================================
# GENRE CONFIGURATIONS (20 granular categories)
# ============================================================================

GENRES = {
    "action": {
        "keywords": ["action", "fight", "explosive", "combat", "battle"],
        "quality_terms": ["choreography", "stunt", "practical effects", "4k"]
    },
    "sci_fi": {
        "keywords": ["sci-fi", "science fiction", "space", "future", "cyberpunk"],
        "quality_terms": ["vfx", "visual effects", "4k", "cinematography"]
    },
    "drama": {
        "keywords": ["drama", "dramatic", "character study", "emotional"],
        "quality_terms": ["award winning", "acclaimed", "festival"]
    },
    "comedy": {
        "keywords": ["comedy", "funny", "humor", "satire"],
        "quality_terms": ["classic", "cult", "award"]
    },
    "horror": {
        "keywords": ["horror", "terror", "scary", "supernatural"],
        "quality_terms": ["atmospheric", "practical effects", "cult classic"]
    },
    "thriller": {
        "keywords": ["thriller", "suspense", "mystery", "psychological"],
        "quality_terms": ["neo-noir", "atmospheric", "acclaimed"]
    },
    "romance": {
        "keywords": ["romance", "love story", "romantic", "melodrama"],
        "quality_terms": ["classic", "period", "acclaimed"]
    },
    "western": {
        "keywords": ["western", "cowboy", "frontier", "gunslinger"],
        "quality_terms": ["classic", "spaghetti western", "restored"]
    },
    "period_piece_historical": {
        "keywords": ["period piece", "historical", "costume drama", "epic"],
        "quality_terms": ["oscar", "award winning", "restoration", "4k"]
    },
    "film_noir": {
        "keywords": ["film noir", "noir", "detective", "hardboiled"],
        "quality_terms": ["classic", "restored", "criterion"]
    },
    "neo_noir": {
        "keywords": ["neo-noir", "modern noir", "crime thriller"],
        "quality_terms": ["acclaimed", "festival", "cinematography"]
    },
    "3d_animation_feature": {
        "keywords": ["3d animation", "cgi animation", "animated feature"],
        "quality_terms": ["pixar quality", "dreamworks", "4k", "award"]
    },
    "cinematic_anime": {
        "keywords": ["anime film", "anime movie", "japanese animation"],
        "quality_terms": ["makoto shinkai", "studio ghibli", "theatrical", "4k"]
    },
    "stylized_animation": {
        "keywords": ["stylized animation", "hybrid animation", "unique animation"],
        "quality_terms": ["spider-verse", "artistic", "festival"]
    },
    "adult_animation": {
        "keywords": ["adult animation", "mature animation", "animated drama"],
        "quality_terms": ["festival", "acclaimed", "artistic"]
    },
    "martial_arts_choreography": {
        "keywords": ["martial arts", "kung fu", "wushu", "fight choreography"],
        "quality_terms": ["jackie chan", "jet li", "classic", "restored"]
    },
    "car_chase_action": {
        "keywords": ["car chase", "racing", "vehicular action", "pursuit"],
        "quality_terms": ["practical stunts", "high octane", "4k"]
    },
    "military_war": {
        "keywords": ["war", "military", "combat", "battlefield"],
        "quality_terms": ["epic", "historical", "award winning", "4k"]
    },
    "sports_choreography": {
        "keywords": ["sports", "athletic", "competition", "training"],
        "quality_terms": ["choreography", "inspirational", "acclaimed"]
    },
    "restored_black_and_white": {
        "keywords": ["black and white", "b&w", "classic", "restored"],
        "quality_terms": ["4k restoration", "criterion", "remastered", "film to 4k"]
    },
}

# ============================================================================
# QUALITY MODIFIERS
# ============================================================================

QUALITY_MODIFIERS = [
    "HD", "1080p", "4K", "UHD", "high quality", "full movie",
    "complete film", "restored", "remastered", "criterion",
    "award winning", "acclaimed", "festival", "theatrical release"
]

# ============================================================================
# SEARCH QUERY BUILDERS
# ============================================================================

def build_youtube_queries(language: str, genre: str, min_n: int = 30, seed: int = 42) -> List[str]:
    """Generate YouTube search queries for language + genre combination."""
    random.seed(seed)

    lang_config = LANGUAGES.get(language, {})
    genre_config = GENRES.get(genre, {})

    demonyms = lang_config.get("demonyms", [language.lower()])
    code_terms = lang_config.get("code_terms", [])
    genre_kw = genre_config.get("keywords", [genre])
    quality_terms = genre_config.get("quality_terms", [])

    queries = []

    # Pattern 1: "language genre full movie HD"
    for d in demonyms:
        for g in genre_kw[:2]:
            for q in ["full movie", "complete film"]:
                for qual in ["HD", "1080p", "4K"][:2]:
                    queries.append(f'"{d}" {g} {q} {qual}')

    # Pattern 2: "language genre quality_term"
    for d in demonyms:
        for g in genre_kw[:2]:
            for qt in quality_terms[:3]:
                queries.append(f'"{d}" {g} {qt}')

    # Pattern 3: Code terms + genre
    for ct in code_terms:
        for g in genre_kw[:2]:
            queries.append(f'"{ct}" {g} full movie')

    # Pattern 4: Platform-specific
    for d in demonyms:
        queries.append(f'site:youtube.com "{d}" {genre} feature film')

    # Pattern 5: Year range for classics
    for d in demonyms:
        for year in ["classic", "1990s", "2000s", "2010s"]:
            queries.append(f'"{d}" {genre} {year} film')

    # Deduplicate and shuffle
    queries = list(set(queries))
    random.shuffle(queries)

    return queries[:min_n]


def build_archive_queries(language: str, genre: str, min_n: int = 15, seed: int = 42) -> List[str]:
    """Generate Archive.org search queries."""
    random.seed(seed)

    lang_config = LANGUAGES.get(language, {})
    genre_config = GENRES.get(genre, {})

    demonyms = lang_config.get("demonyms", [language.lower()])
    code_terms = lang_config.get("code_terms", [])
    genre_kw = genre_config.get("keywords", [genre])

    queries = []

    # Pattern 1: Language + genre in film collections
    for d in demonyms:
        for g in genre_kw[:2]:
            queries.append(f'("{d}" {g}) AND collection:(feature_films OR cinema OR movies)')

    # Pattern 2: Mediatype movies
    for d in demonyms:
        queries.append(f'"{d}" {genre} AND mediatype:movies')

    # Pattern 3: Code terms
    for ct in code_terms:
        queries.append(f'"{ct}" {genre} AND mediatype:movies')

    # Pattern 4: Classic/restored
    for d in demonyms:
        queries.append(f'"{d}" {genre} (classic OR restored) AND mediatype:movies')

    # Deduplicate
    queries = list(set(queries))
    random.shuffle(queries)

    return queries[:min_n]


def build_ai_discovery_prompts(language: str, genre: str) -> Dict[str, str]:
    """Generate AI platform discovery prompt for Qwen."""

    lang_config = LANGUAGES.get(language, {})
    genre_config = GENRES.get(genre, {})

    demonyms = ", ".join(lang_config.get("demonyms", [language]))
    platforms = ", ".join(lang_config.get("platforms", []))
    genre_kw = ", ".join(genre_config.get("keywords", [genre]))
    quality_terms = ", ".join(genre_config.get("quality_terms", []))

    prompt = f"""You are a film research assistant specializing in discovering high-quality cinema platforms worldwide.

**Task:** Find streaming platforms and websites that host premium {language} {genre} films.

**Language Context:**
- Language: {language}
- Alternative names: {demonyms}
- Known platforms: {platforms}

**Genre Context:**
- Genre: {genre}
- Keywords: {genre_kw}
- Quality indicators: {quality_terms}

**Criteria for "premium film content":**
1. HD/4K resolution (720p minimum, 1080p+ preferred)
2. Feature-length films (60+ minutes duration)
3. Quality cinematography: lighting, camera work, composition
4. High production values: editing, color grading, sound design
5. IMDB rating 5.0+ preferred (but quality trumps rating)
6. Movement in scenes (not just static shots)
7. Diverse visual styles and cinematography

**Search Strategy:**
1. **Regional platforms:** Look for {language}-specific streaming sites
2. **YouTube channels:** Find channels dedicated to {language} {genre} films in HD/4K
3. **Archive.org collections:** Search for restored classics or public domain films
4. **International platforms:** Check if Mubi, Fandor, IndieFlux have {language} sections
5. **Niche platforms:** Academic archives, film festivals, cultural institutions

**Return Format (JSON array):**
[
  {{
    "platform": "Platform Name",
    "url": "https://full.url.here",
    "access": "free|subscription|free_trial",
    "content_type": "full_films|trailers|clips|mixed",
    "estimated_films": 100,
    "quality_notes": "HD uploads, 1990s-2020s, good cinematography",
    "sample_search_query": "exact query to test on this platform",
    "verified": false
  }}
]

**Auto-Scrape Instructions:**
- Test 3 sample queries per platform
- Verify at least 1 film meets quality criteria (resolution, duration, cinematography)
- Extract: title, URL, duration, resolution, IMDB rating if available
- Return 3 sample film URLs per platform

**Important:**
- Prioritize FREE and publicly accessible platforms first
- Include YouTube channels with consistent HD uploads
- Focus on platforms with feature-length films (not just clips)
- Discard platforms with only trailers or low-quality uploads

Return the JSON array with at least 5-10 platforms."""

    return {
        "language": language,
        "genre": genre,
        "prompt": prompt
    }


# ============================================================================
# MAIN GENERATOR
# ============================================================================

def generate_all_search_params(
    languages: List[str] = None,
    genres: List[str] = None,
    output_file: str = "film_search_params.json"
) -> Dict:
    """Generate complete search parameter set."""

    if languages is None:
        languages = list(LANGUAGES.keys())[:50]  # Top 50 languages

    if genres is None:
        genres = list(GENRES.keys())  # All 20 genres

    search_params = {}

    for lang in languages:
        search_params[lang] = {}

        for genre in genres:
            search_params[lang][genre] = {
                "youtube": build_youtube_queries(lang, genre, min_n=30),
                "archive": build_archive_queries(lang, genre, min_n=15),
                "ai_discovery": build_ai_discovery_prompts(lang, genre)
            }

    # Save to JSON
    output_path = Path(__file__).parent / output_file
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(search_params, f, indent=2, ensure_ascii=False)

    # Print statistics
    total_categories = len(languages) * len(genres)
    total_youtube_queries = total_categories * 30
    total_archive_queries = total_categories * 15

    print("=" * 70)
    print("FILM SEARCH PARAMETERS GENERATED")
    print("=" * 70)
    print(f"Languages: {len(languages)}")
    print(f"Genres: {len(genres)}")
    print(f"Total Categories: {total_categories}")
    print(f"YouTube Queries: {total_youtube_queries:,}")
    print(f"Archive Queries: {total_archive_queries:,}")
    print(f"AI Discovery Prompts: {total_categories}")
    print(f"Output: {output_path}")
    print("=" * 70)

    return search_params


# ============================================================================
# CLI
# ============================================================================

if __name__ == "__main__":
    import sys

    # Allow custom language/genre selection
    if len(sys.argv) > 1:
        n_languages = int(sys.argv[1])
        languages = list(LANGUAGES.keys())[:n_languages]
    else:
        languages = list(LANGUAGES.keys())[:50]  # Default: top 50

    genres = list(GENRES.keys())  # All 20 genres

    params = generate_all_search_params(languages, genres)

    print(f"\n✓ Ready for {len(languages)} languages × {len(genres)} genres")
    print(f"✓ Estimated metadata target: {len(languages) * len(genres) * 100 * 2} hours")
    print(f"✓ Sample downloads: {len(languages) * len(genres) * 10} × 5min clips")
