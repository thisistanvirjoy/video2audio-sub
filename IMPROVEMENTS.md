# Improvements for Non-English Subtitles and Long Videos

## Summary of Changes

This update addresses several critical issues:
1. **Non-English subtitle download failures** (especially Bangla/Banglish)
2. **Language detection** for subtitles and videos
3. **Long video processing failures**
4. **Better subtitle format handling**

## Key Improvements

### 1. Enhanced Subtitle Download (`youtube_downloader.py`)

**Problems Fixed:**
- Subtitle downloads failing for non-English languages
- Hardcoded language preferences causing issues
- Poor file detection after download

**Changes:**
- ✅ **Multi-format support**: Automatically tries SRT, VTT, and other formats
- ✅ **Language normalization**: Handles language variants (e.g., 'bn-BD' → 'bn')
- ✅ **Better file detection**: Searches for downloaded files with language suffixes
- ✅ **Fallback mechanisms**: Tries multiple formats and language codes automatically
- ✅ **Improved error handling**: More informative error messages

**Code Changes:**
- `download_subtitle()` now tries multiple formats and language variants
- Automatically finds downloaded files even if yt-dlp adds language suffixes
- Better handling of Bangla and code-switched (Banglish) content

### 2. Language Detection (`utils/language_detector.py`)

**New Features:**
- ✅ **Automatic language detection** using `langdetect` library
- ✅ **Code-switching detection** (e.g., Banglish - Bangla + English)
- ✅ **Confidence scores** for detected languages
- ✅ **Multiple language detection** (shows top 3 languages)
- ✅ **Special handling for Bangla** with character-based detection

**Detection Capabilities:**
- Detects primary language from subtitle content
- Identifies mixed/code-switched languages (e.g., Banglish)
- Shows confidence scores for each detected language
- Handles Unicode characters properly (Bangla, Hindi, etc.)

**Example Output:**
```
Detected language: Bangla (code: bn, confidence: 87%) [Code-switched/mixed content]
Also detected: English (12%)
```

### 3. Long Video Processing Improvements

**Problems Fixed:**
- Audio conversion timeouts for long videos
- Memory issues with large files
- Processing failures for videos > 1 hour

**Changes:**
- ✅ **Dynamic timeout calculation**: Based on file size (1 minute per 100MB)
- ✅ **Optimized format selection**: Uses lower quality for very long videos to speed up processing
- ✅ **Better memory management**: Limits threads and processing resources
- ✅ **Improved error handling**: Better error messages for long video issues

**Code Changes:**
- `download_audio()` now checks video duration and optimizes settings
- `convert_to_wav()` uses dynamic timeouts based on file size
- Better resource management for long video processing

### 4. GUI Language Display

**New Features:**
- ✅ **Real-time language detection** during processing
- ✅ **Display of detected languages** in the status log
- ✅ **Code-switching indicators** for mixed content
- ✅ **Language mismatch warnings** when requested ≠ detected

**GUI Enhancements:**
- Shows detected language with confidence scores
- Indicates if content is code-switched (e.g., Banglish)
- Warns if requested language doesn't match detected language
- Better language name display (e.g., "Bangla" instead of "bn")

## Installation

Install the new dependency:

```bash
pip install langdetect>=1.0.9
```

Or reinstall all dependencies:

```bash
pip install -r requirements.txt
pip install -e .
```

## Usage

### For Bangla/Banglish Content

1. **Paste YouTube URL** with Bangla or Banglish content
2. **Select subtitle language** (or let it auto-select)
3. **Process** - the system will:
   - Automatically detect available subtitles
   - Download in the best format (SRT/VTT)
   - Detect actual language content
   - Show language detection results in the log

### Example Output for Banglish Video

```
Video: Example Banglish Video
Video ID: abc123xyz
Using subtitle language: bn (Bangla) - auto-generated
Detecting subtitle language...
Detected language: Bangla (code: bn, confidence: 78%) [Code-switched/mixed content]
Also detected: English (21%)
Note: Requested language (bn) matches detected language
```

### For Long Videos (> 1 hour)

1. **Paste URL** - system automatically detects video length
2. **Processing** will:
   - Use optimized settings for long videos
   - Apply dynamic timeouts
   - Process in chunks if needed
   - Show progress updates

## Testing

Test with:
1. **Bangla videos**: Should properly download and detect Bangla subtitles
2. **Banglish videos**: Should detect code-switching
3. **Long videos** (> 1 hour): Should process without timeout errors
4. **Multiple languages**: Should handle various subtitle languages

## Troubleshooting

### Subtitle Download Still Fails

1. Check if subtitles are available on YouTube
2. Try manually selecting a different language from the dropdown
3. Check the log for specific error messages
4. The system will try multiple formats automatically

### Language Detection Not Working

1. Ensure `langdetect` is installed: `pip install langdetect`
2. Check if subtitle file has enough text (needs at least 10 characters)
3. Mixed content (Banglish) may show lower confidence but will still work

### Long Video Still Fails

1. Check available disk space
2. Ensure FFmpeg is properly installed
3. Try processing shorter segments first
4. Check system memory availability

## Technical Details

### Language Detection Algorithm

1. **Preprocessing**: Removes timestamps, HTML tags, special characters
2. **Primary Detection**: Uses `langdetect` library (Google's language detection)
3. **Code-Switching Detection**: 
   - Checks for multiple languages with significant confidence
   - Special handling for Bangla + English (Banglish)
   - Character-based detection for Bangla script
4. **Confidence Scoring**: Provides confidence scores for each detected language

### Subtitle Download Algorithm

1. **Language Normalization**: Normalizes language codes (bn-BD → bn)
2. **Format Priority**: Tries SRT first, then VTT, then other formats
3. **File Detection**: Searches for files with various naming patterns
4. **Retry Logic**: Automatic retries with exponential backoff

### Long Video Handling

1. **Duration Check**: Checks video duration before processing
2. **Format Optimization**: Uses lower quality for very long videos
3. **Dynamic Timeouts**: Calculates timeout based on file size
4. **Resource Management**: Limits threads and memory usage

## Future Improvements

- [ ] Batch processing for multiple videos
- [ ] Progress bar for long video processing
- [ ] Preview detected language before processing
- [ ] Export language detection results to CSV
- [ ] Support for more code-switched languages
