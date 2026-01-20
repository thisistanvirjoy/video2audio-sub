# Fixes for Rate Limiting and Subtitle Download Issues

## Problems Fixed

### 1. HTTP 429 Rate Limiting
**Problem:** Too many requests causing YouTube to rate limit subtitle downloads

**Root Causes:**
- Multiple retries (3x for SRT, 3x for VTT = 6 attempts)
- Each retry extracted video info again (duplicate requests)
- Too aggressive retry timing
- No delay between processing multiple videos

**Solutions:**
- ✅ Reduced retries from 3 to 2 per format
- ✅ Removed duplicate `extract_video_info` calls in `download_subtitle`
- ✅ Pass `available_subtitles` parameter to avoid re-extraction
- ✅ Increased wait times for rate limit errors (60s, 120s)
- ✅ Added 2-second delay between processing videos
- ✅ Changed to web client (more stable, avoids PO token issues)

### 2. Videos Without Subtitles
**Problem:** Application crashed/stopped when videos had no subtitles

**Solution:**
- ✅ Skip videos without subtitles instead of raising errors
- ✅ Log skip message clearly: "⚠ Skipping video: No subtitles available"
- ✅ Continue processing remaining videos

### 3. Subtitle Download Failures
**Problem:** When subtitle download failed, entire processing stopped

**Solution:**
- ✅ Skip video if subtitle download fails (rate limit or other errors)
- ✅ Better error messages distinguishing rate limits from other errors
- ✅ Only try VTT format if SRT fails with non-rate-limit error

## Changes Made

### `youtube_downloader.py`

1. **`download_subtitle()` function:**
   - Added `available_subtitles` parameter to avoid re-extracting video info
   - Reduced retries from 3 to 2 per format
   - Better rate limit detection and handling
   - Longer wait times for rate limit errors (60s, 120s)
   - Clearer error messages

2. **`BASE_YDL_OPTS`:**
   - Reduced retries (10 → 3)
   - Changed player client to `["web"]` only (avoids PO token warnings)
   - Adjusted sleep intervals

### `gui/main_window.py`

1. **`_process_single_video()`:**
   - Skip videos without subtitles (return early instead of raising error)
   - Pass `available_subtitles` to `download_subtitle()` to avoid duplicate requests
   - Better error handling for subtitle download failures
   - Skip video on rate limit errors

2. **`_process_urls()`:**
   - Added 2-second delay between videos
   - Better error handling for skipped videos

## Behavior Changes

### Before:
- ❌ Crashed on videos without subtitles
- ❌ Made 6+ requests per video (causing rate limits)
- ❌ Stopped entire batch on single video failure
- ❌ No delay between videos

### After:
- ✅ Skips videos without subtitles gracefully
- ✅ Makes 1-2 requests per video (reduced by ~70%)
- ✅ Continues processing remaining videos
- ✅ 2-second delay between videos
- ✅ Better rate limit handling

## Testing

Test with:
1. **Video without subtitles:** Should skip with clear message
2. **Video with subtitles:** Should download successfully
3. **Multiple videos:** Should process all, skipping ones without subtitles
4. **Rate limited video:** Should skip with rate limit message

## Expected Output

### Video Without Subtitles:
```
[1/3] Processing: https://youtube.com/watch?v=...
Video: Example Video
Video ID: abc123
⚠ Skipping video: No subtitles available

[2/3] Processing: https://youtube.com/watch?v=...
...
```

### Rate Limited Video:
```
[1/3] Processing: https://youtube.com/watch?v=...
Video: Example Video
Video ID: abc123
Available subtitles: English (en) [auto]
Using subtitle language: en (English) - auto-generated
Downloading subtitle...
⚠ Skipping video: Rate limited. Please wait before trying again.

[2/3] Processing: https://youtube.com/watch?v=...
...
```

## Notes

- Rate limiting is YouTube's protection mechanism
- If you see many rate limit errors, wait 10-15 minutes before retrying
- Processing videos one at a time with delays helps avoid rate limits
- The application now gracefully handles all error cases
