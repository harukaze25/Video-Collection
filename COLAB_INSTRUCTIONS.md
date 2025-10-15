# Google Colab Execution Instructions

## 📋 Files to Upload to Colab

**Core Scripts (Required):**
1. ✅ CELL_1_INSTALL.py
2. ✅ CELL_2_MOUNT_DRIVE.py
3. ✅ CELL_3_DISCOVERY.py
4. ✅ CELL_4_SAMPLING.py

**Helper Modules (Required):**
5. ✅ llm_helpers_film.py
6. ✅ quality_filters.py
7. ✅ film_search_params.json (or generate with search_params_generator.py)

**Configuration (Optional):**
8. ✅ .env (with your API keys)
9. ✅ load_env.py (to load .env in Colab)

---

## 🚀 Execution Steps

### Step 1: Upload Files
1. Open Google Colab: https://colab.research.google.com
2. Upload all files listed above to `/content/` in Colab
3. If you have a `.env` file, upload it too

### Step 2: Load Environment Variables (Optional)
```python
# If you uploaded .env file
!python load_env.py
```

Or set keys manually:
```python
import os
os.environ['QWEN_API_KEY'] = 'sk-956e36ba254f4818bd7f7b6d8eaece60'
os.environ['USE_LLM'] = '1'
```

### Step 3: Run CELL 1 - Install Dependencies
```python
!python CELL_1_INSTALL.py
```
**Expected:** ✓ All packages installed successfully

### Step 4: Run CELL 2 - Mount Google Drive
```python
!python CELL_2_MOUNT_DRIVE.py
```
**Expected:**
- ✓ Google Drive mounted at /content/drive
- ✓ Directories created in MyDrive/v7_PremiumVideo/

### Step 5: Run CELL 3 - Film Discovery
```python
%run CELL_3_DISCOVERY.py
```
**Expected Duration:** 2-6 hours
**Output:**
- Discovers 100 films per category (language × genre)
- Saves to: `/content/drive/MyDrive/v7_PremiumVideo/manifests/discovery_report.csv`
- Creates Google Sheet with all metadata

### Step 6: Run CELL 4 - Video Sampling
```python
%run CELL_4_SAMPLING.py
```
**Expected Duration:** 1-4 hours
**Output:**
- Downloads top 10 films per category
- Extracts 5-minute samples
- Saves to: `/content/drive/MyDrive/v7_PremiumVideo/clips/{language}/{genre}/`

---

## 🎛️ Configuration Options

### Run Subset of Languages/Genres
Edit CELL_3_DISCOVERY.py before running:
```python
# At the bottom of main() function, change:
pipeline.run()  # All languages/genres

# To:
pipeline.run(
    languages=["Indian_Hindi", "Korean", "Japanese"],
    genres=["action", "sci_fi", "drama"]
)
```

### Adjust Films per Category
Edit CELL_3_DISCOVERY.py:
```python
class Config:
    FILMS_TO_FIND = 50  # Change from 100 to 50
```

### Adjust Samples per Category
Edit CELL_4_SAMPLING.py:
```python
class Config:
    SAMPLES_PER_CATEGORY = 5  # Change from 10 to 5
```

### Disable LLM (Faster Discovery)
```python
import os
os.environ['USE_LLM'] = '0'
%run CELL_3_DISCOVERY.py
```

---

## 📂 Output Structure in Google Drive

```
/content/drive/MyDrive/v7_PremiumVideo/
├── clips/                              # Video samples
│   ├── Indian_Hindi/
│   │   ├── action/
│   │   │   ├── Film1_abc123.mp4
│   │   │   └── Film2_def456.mp4
│   │   ├── sci_fi/
│   │   └── drama/
│   ├── Korean/
│   └── ...
│
├── manifests/                          # CSV files
│   ├── discovery_report.csv           # All films found
│   └── samples_manifest.csv           # All samples downloaded
│
├── metadata/                           # Additional metadata
├── cache/                              # Resume state
│   ├── seen_films.json
│   └── sampled_films.json
└── logs/                               # Future use
```

---

## 🔑 API Keys Reference

### Qwen API (Required for AI Discovery)
- **Get key:** https://dashscope.console.aliyun.com/
- **Current key:** `sk-956e36ba254f4818bd7f7b6d8eaece60`
- **Endpoint:** Singapore International Edition
- **Usage:** AI platform discovery, quality assessment

### TMDB API (Optional)
- **Get key:** https://www.themoviedb.org/settings/api
- **Free tier:** Yes
- **Usage:** IMDB rating validation
- **Note:** Optional, discovery works without it

### YouTube API (Optional)
- **Get key:** https://console.cloud.google.com/apis/credentials
- **Note:** yt-dlp works WITHOUT this key

---

## ⚡ Performance Expectations

### Discovery (CELL_3)
- **10 languages × 20 genres = 200 categories**
- **100 films per category = 20,000 films**
- **Runtime:** ~2-4 hours
- **Output:** ~40,000 hours of film metadata

### Sampling (CELL_4)
- **10 per category = 2,000 samples**
- **5 minutes each = 167 hours of samples**
- **Runtime:** ~1-3 hours
- **Storage:** ~20-40GB

---

## 🔧 Troubleshooting

### "ModuleNotFoundError"
**Solution:** Run CELL_1_INSTALL.py first

### "film_search_params.json not found"
**Option A:** Upload the pre-generated file
**Option B:** Generate in Colab:
```python
!python search_params_generator.py 10  # 10 languages
```

### "Google Drive not mounted"
**Solution:** Run CELL_2_MOUNT_DRIVE.py and authorize when prompted

### "Qwen API 401 error"
**Solution:** Check your QWEN_API_KEY is set correctly:
```python
import os
print(os.getenv('QWEN_API_KEY'))
```

### "yt-dlp download failed"
**Solution:** Normal - some videos are region-locked or removed. Pipeline continues.

### "Google Sheets JSON error"
**Solution:** Already fixed - batched uploads prevent this. CSV backup always available.

### Colab Disconnects
**Solution:**
- CELL_3 saves progress to `cache/seen_films.json`
- Re-running continues from where it left off
- No duplicate discovery

---

## 📊 Monitoring Progress

### During Discovery (CELL_3)
```
================================================================================
PROCESSING: Indian_Hindi_action
================================================================================

[YOUTUBE] Searching 30 queries...
  [1] "hindi" action full movie HD
  [2] "bollywood" action 4K
  ...

[ARCHIVE] Searching 15 queries...
  ...

✓ Indian_Hindi_action: 127 films discovered
```

### During Sampling (CELL_4)
```
================================================================================
SAMPLING: Indian_Hindi_action
================================================================================
Sampling top 10 films...
Indian_Hindi_action: 100%|████████████| 10/10 [05:23<00:00, 32.35s/it]
  [DOWNLOAD] Sholay_1975_4K...
  [EXTRACT] Creating 5min sample...
  ✓ Saved: Indian_Hindi/action/Sholay_abc123.mp4
✓ Indian_Hindi_action: 10 samples collected
```

---

## 🎯 Quick Test Run

Want to test before full run? Try this:

```python
# 1. Install
!python CELL_1_INSTALL.py

# 2. Mount Drive
!python CELL_2_MOUNT_DRIVE.py

# 3. Generate small search params (2 languages, 5 genres)
!python search_params_generator.py 2

# 4. Edit CELL_3 to reduce targets
import os
os.environ['USE_LLM'] = '0'  # Faster

# Then manually edit CELL_3_DISCOVERY.py:
# Config.FILMS_TO_FIND = 10  # Instead of 100

# 5. Run discovery
%run CELL_3_DISCOVERY.py

# 6. Run sampling
%run CELL_4_SAMPLING.py
```

**Expected:** ~20 films found, ~2 samples per category, ~30 minutes total

---

## 🔗 Additional Resources

- [README.md](README.md) - Full technical documentation
- [search_params_generator.py](search_params_generator.py) - Query generation
- [quality_filters.py](quality_filters.py) - Filtering logic
- [llm_helpers_film.py](llm_helpers_film.py) - AI discovery

---

## ✅ Final Checklist

Before running full pipeline:
- [ ] All files uploaded to Colab
- [ ] CELL_1 completed (dependencies installed)
- [ ] CELL_2 completed (Drive mounted)
- [ ] API keys set (QWEN_API_KEY minimum)
- [ ] film_search_params.json exists
- [ ] Understand expected runtime (4-10 hours total)
- [ ] Have ~50-100GB free in Google Drive

**Ready to go!** 🚀
