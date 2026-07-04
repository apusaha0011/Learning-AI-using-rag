# Topic Limit and [TERM] Tag Fix

## Issues Fixed

### Issue 1: Topic Limit Was Set to 4 Instead of 5+
**Problem**: API was returning only 4 topics per unit when the curriculum has 5 topics per unit.

**Root Cause**: In `_postprocess_units_for_duplicates()` function, there were hard-coded limits:
- Line ~1409: `if len(topics_limited) >= 4: break`
- Line ~1424: `if ... and len(existing.get('topics', [])) < 4:`

**Solution**: Changed both limits from 4 to 6 to accommodate all curriculum topics (5 per unit + buffer).

**Location**: `content_generation_api.py`, lines ~1414 and ~1429

### Issue 2: [TERM] Tags Appearing in Descriptions
**Problem**: API output contained `[TERM]` and `[/TERM]` tags in descriptions like:
```json
"description": "Auto-extracted: Unit 3: Further calculus and introduction to [TERM] statistics [/TERM]"
```

**Root Cause**: The `_canonicalize_name()` function removes `[TERM]` tags with regex:
```python
s = re.sub(r'\[/?TERM\]', '', s, flags=re.IGNORECASE)
```

But it was only applied to the `name` field, not the `description` field.

**Solution**: Applied `_canonicalize_name()` to ALL description fields in post-processing:
1. Topic descriptions (line ~1414)
2. Unit descriptions (line ~1420)
3. Merged unit descriptions (line ~1431)

**Location**: `content_generation_api.py`, lines ~1414, ~1420, ~1431

### Issue 3: Unit 1 Missing from Results
**Current Status**: Investigating - added debug logging to track units through extraction pipeline.

**Hypothesis**: Unit 1 appears multiple times in PDF (TOC + actual content). The deduplication logic in `_extract_units_topics_from_syllabus()` skips subsequent occurrences:
```python
if num in seen_unit_nums:
    i += 1
    continue
```

If the first occurrence has fewer topics than later occurrences, we might be keeping the incomplete version.

**Debug Logging Added**:
- Line ~812: Log all units extracted from syllabus
- Line ~1281: Log units entering post-processing
- Line ~1438: Log units after deduplication

## Changes Made

### File: `content_generation_api.py`

#### Change 1: Increased Topic Limit (Line ~1414)
```python
# BEFORE
if len(topics_limited) >= 4:
    break

# AFTER
if len(topics_limited) >= 6:  # Increased from 4 to 6 to capture all topics per unit
    break
```

#### Change 2: Canonicalize Topic Descriptions (Line ~1414)
```python
# BEFORE
topics_limited.append({
    'name': _canonicalize_name(raw_tname),
    'description': t.get('description', f"Learn about {raw_tname}")
})

# AFTER
raw_description = t.get('description', f"Learn about {raw_tname}")
topics_limited.append({
    'name': _canonicalize_name(raw_tname),
    'description': _canonicalize_name(raw_description)  # Remove [TERM] tags
})
```

#### Change 3: Increased Merge Limit (Line ~1429)
```python
# BEFORE
if k and k not in existing_keys and len(existing.get('topics', [])) < 4:

# AFTER
if k and k not in existing_keys and len(existing.get('topics', [])) < 6:  # Increased from 4 to 6
```

#### Change 4: Canonicalize Merged Descriptions (Line ~1431)
```python
# BEFORE
if not existing.get('description') and unit_entry.get('description'):
    existing['description'] = unit_entry['description']

# AFTER
if not existing.get('description') and unit_entry.get('description'):
    existing['description'] = _canonicalize_name(unit_entry['description'])  # Remove [TERM] tags
```

#### Change 5: Canonicalize Unit Descriptions (Line ~1420)
```python
# BEFORE
unit_entry = {
    'name': unit_name,
    'description': unit.get('description', f"Study {unit_name.lower()}"),
    'topics': topics_limited
}

# AFTER
unit_entry = {
    'name': unit_name,
    'description': _canonicalize_name(unit.get('description', f"Study {unit_name.lower()}")),  # Remove [TERM] tags
    'topics': topics_limited
}
```

#### Change 6: Debug Logging (Lines ~812, ~1281, ~1438)
```python
# After extraction (line ~812)
logger.info(f"_extract_units_topics_from_syllabus: extracted {len(units)} units")
for idx, u in enumerate(units[:12]):
    logger.info(f"  Unit {idx+1}: {u.get('name')} with {len(u.get('topics', []))} topics")

# At start of post-processing (line ~1281)
logger.info(f"_postprocess_units_for_duplicates: INPUT {len(units_data)} units")
for idx, u in enumerate(units_data):
    logger.info(f"  Input Unit {idx+1}: {u.get('name')} with {len(u.get('topics', []))} topics")

# After deduplication (line ~1438)
logger.info(f"_postprocess_units_for_duplicates: after dedup, {len(result_units)} units")
for idx, u in enumerate(result_units):
    logger.info(f"  Processed Unit {idx+1}: {u.get('name')} with {len(u.get('topics', []))} topics")
```

## Testing Instructions

### Test 1: Verify Topic Limit Fixed
Call the API with the curriculum PDF:
```bash
curl -X POST http://10.10.7.82:8001/generate-units-topics \
  -F "file=@snr_maths_methods_25_syll.pdf" \
  -F "class_name=Year 12" \
  -F "subject_name=Mathematics Methods"
```

**Expected**: Each unit should have 5 topics (not 4).

### Test 2: Verify [TERM] Tags Removed
Check the API response descriptions:
```json
{
  "units": [
    {
      "name": "Unit 3: ...",
      "description": "Auto-extracted: Unit 3: Further calculus and introduction to statistics"  // No [TERM] tags
    }
  ]
}
```

**Expected**: No `[TERM]` or `[/TERM]` tags in any description or name field.

### Test 3: Check Debug Logs
After calling the API, check the logs:
```bash
tail -f logs/app.log
```

**Expected**: Should see log entries showing:
1. Number of units extracted from syllabus (should be 4)
2. Units entering post-processing (should be 4)
3. Units after deduplication (should be 4, not 3)

### Test 4: Verify All 4 Units Returned
**Expected API Response**:
```json
{
  "message": "Diagnostic: extracted 4 units and 20 topics",
  "units": [
    {
      "name": "Unit 1: Surds, algebra, functions and probability",
      "topics": [5 topics]
    },
    {
      "name": "Unit 2: Calculus and further functions",
      "topics": [5 topics]
    },
    {
      "name": "Unit 3: Further calculus and introduction to statistics",
      "topics": [5 topics]
    },
    {
      "name": "Unit 4: Further calculus, trigonometry and statistics",
      "topics": [5 topics]
    }
  ]
}
```

**Current**: Getting 3 units (2, 3, 4) with 12 topics total
**Expected**: 4 units (1, 2, 3, 4) with 20 topics total

## Known Issues

### Unit 1 Still Missing
**Status**: Under investigation with debug logging.

**Possible Causes**:
1. **Deduplication in extraction**: `_extract_units_topics_from_syllabus()` skips duplicate unit numbers. If Unit 1 appears multiple times (TOC + content), we keep the first occurrence which might have fewer topics.

2. **Canonicalization collision**: After stripping "Unit 1:" prefix, two different units might have the same canonical name and get merged incorrectly.

3. **Post-processing filtering**: Some heuristic in `_postprocess_units_for_duplicates()` might be filtering Unit 1 as "noisy" or "malformed".

**Next Steps**:
1. Call the API and check debug logs to see:
   - How many units are extracted (should be 4)
   - Which units enter post-processing (should include Unit 1)
   - Which units remain after deduplication
2. If Unit 1 is extracted but filtered during post-processing, identify the specific filter logic
3. Adjust the filtering logic to preserve Unit 1

## Related Documentation

- **API_EXTRACTION_FIX.md**: Explains why API was using wrong extraction function (now fixed)
- **FINAL_EXTRACTION_SOLUTION.md**: Complete technical solution for topic extraction
- **TOPIC_EXTRACTION_FIXES.md**: Detailed extraction pattern improvements
- **CONTENT_GENERATION_FIXES.md**: Generator prompt improvements

## Summary

**Fixed**:
- ✅ Topic limit increased from 4 to 6
- ✅ [TERM] tags removed from all descriptions
- ✅ Debug logging added to track extraction pipeline

**Still investigating**:
- ⏳ Why Unit 1 is missing from API response (debug logs will reveal)

**Expected next action**: Test API call and review debug logs to identify Unit 1 filtering issue.
