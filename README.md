# hardcut

A minimal Python 3.11+ command-line tool that removes hard-coded time ranges from local videos. Supports both direct FFmpeg processing and LosslessCut-compatible export. No cloud services required.

## Features

- Export cut segments to LosslessCut-compatible CSV format
- Direct FFmpeg processing for automated workflows
- Remove predefined time segments from videos
- Automatic segment merging and optimization
- Frame-aligned cutting to reduce A/V drift
- Stream copy for fast processing (with re-encode fallback)
- Comprehensive error handling and validation

## Requirements

- Python 3.11 or higher
- FFmpeg installed and available in PATH

### Installing FFmpeg

**macOS (using Homebrew):**
```bash
brew install ffmpeg
```

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install ffmpeg
```

**Windows:**
Download from [https://ffmpeg.org/download.html](https://ffmpeg.org/download.html)

## Installation

1. Clone or download this project
2. Install dependencies:
```bash
cd hardcut
pip install -e .
```

## Usage

### 1. Edit Cut Ranges

Edit the `CUTS` list in `src/hardcut/main.py` to define the time ranges you want to remove (in seconds):

```python
CUTS = [
    {"start": 10.0, "end": 20.0},   # Remove 10s-20s
    {"start": 45.0, "end": 60.0},   # Remove 45s-60s  
    {"start": 120.0, "end": 135.0}, # Remove 120s-135s
]
```

### 2. Choose Your Workflow

#### Option A: LosslessCut Export (Recommended)

Generate a cut list file that you can import into LosslessCut for precise, visual editing:

```bash
python -m hardcut.main --input "/path/to/input.mp4" --export-losslesscut cuts.csv
```

Then open your video in [LosslessCut](https://mifi.github.io/lossless-cut/), import the CSV, and export your edited video.

#### Option B: Direct FFmpeg Processing 

Process the video directly using FFmpeg:

```bash
python -m hardcut.main --input "/path/to/input.mp4" --output "/path/to/output.mp4" --use-ffmpeg
```

### Command-Line Options

- `--input`: Input video file path (required)
- `--export-losslesscut CSVFILE`: Export cut segments to LosslessCut-compatible CSV file
- `--use-ffmpeg`: Use FFmpeg to process video directly
- `--output`: Output video file path (required when using `--use-ffmpeg`)
- `--min-gap-merge`: Merge cut segments separated by gaps smaller than this value in seconds (default: 0.5)
- `--min-segment`: Drop cut segments shorter than this value in seconds (default: 0.2)
- `--reencode`: Force re-encoding instead of stream copy (FFmpeg mode only)

### Examples

**Export to LosslessCut:**
```bash
python -m hardcut.main --input "movie.mp4" --export-losslesscut movie_cuts.csv
```

**Direct FFmpeg processing with custom settings:**
```bash
python -m hardcut.main \
  --input "movie.mp4" \
  --output "movie_clean.mp4" \
  --use-ffmpeg \
  --min-gap-merge 1.0 \
  --min-segment 0.5
```

**Force re-encoding for compatibility:**
```bash
python -m hardcut.main \
  --input "input.mp4" \
  --output "output.mp4" \
  --use-ffmpeg \
  --reencode
```

## LosslessCut Workflow

LosslessCut provides the most precise and user-friendly editing experience:

### Why Use LosslessCut?

- ✅ **Visual interface** - See exactly what you're cutting
- ✅ **Frame-perfect precision** - No keyframe seeking issues
- ✅ **Fast processing** - Uses stream copy (no re-encoding)
- ✅ **Preview cuts** - Review segments before exporting
- ✅ **No quality loss** - Lossless processing

### Step-by-Step Workflow

1. **Generate cut list:**
   ```bash
   python -m hardcut.main --input "your_video.mp4" --export-losslesscut cuts.csv
   ```

2. **Install LosslessCut:**
   - Download from [https://mifi.github.io/lossless-cut/](https://mifi.github.io/lossless-cut/)
   - Available for Windows, macOS, and Linux

3. **Import and edit:**
   - Open your video file in LosslessCut
   - File → Import cut segments → Select your `cuts.csv` file
   - Review the red cut regions (segments to remove)
   - Adjust timestamps if needed

4. **Export:**
   - Click Export → Choose output location
   - LosslessCut will create your ad-free video

### CSV Format

The generated CSV uses LosslessCut's standard format:

```csv
start,end,name
86.00,94.00,Cut 1 (01:26-01:34)
106.00,122.00,Cut 2 (01:46-02:02)
221.00,229.00,Cut 3 (03:41-03:49)
```

- `start,end`: Time ranges in seconds to remove
- `name`: Descriptive label for each cut segment

## How It Works

1. **Probe**: Analyzes input video to get duration and frame rate
2. **Normalize**: Sorts, merges, and validates cut segments
3. **Compute**: Calculates the complement ranges (parts to keep)
4. **Align**: Snaps boundaries to frame boundaries to reduce drift
5. **Export**: Uses FFmpeg to extract and concatenate keep ranges

## Stream Copy vs Re-encoding

The tool prefers **stream copy** (`-c copy`) for fast processing:
- ✅ Fast processing (seconds vs minutes)
- ✅ No quality loss
- ⚠️ May have keyframe alignment issues

**Re-encoding** is used as fallback or when `--reencode` is specified:
- ⚠️ Slower processing 
- ⚠️ Slight quality loss due to compression
- ✅ Better A/V synchronization
- ✅ More compatible output

**Tip**: Keep your cut points aligned to keyframes (usually every 1-2 seconds) to maximize stream copy success.

## Testing

Run the unit tests:
```bash
pytest tests/
```

Or install with test dependencies:
```bash
pip install -e ".[test]"
pytest tests/
```

## Error Handling

The tool provides clear error messages for common issues:
- Missing input files
- Invalid output directories
- FFmpeg not found
- Empty results after cutting
- Invalid cut ranges

## Project Structure

```
hardcut/
├── src/hardcut/
│   ├── __init__.py
│   ├── main.py          # CLI and main logic
│   ├── ranges.py        # Time range calculations
│   └── ffmpeg_tools.py  # FFmpeg operations
├── tests/
│   └── test_ranges.py   # Unit tests
├── pyproject.toml       # Project configuration
└── README.md           # This file
```

## License

This project is provided as-is for educational and personal use.