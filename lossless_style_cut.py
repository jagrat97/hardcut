#!/usr/bin/env python3
"""
LosslessCut-style cutting using FFmpeg with precise segment extraction.
This mimics LosslessCut's approach: extract segments and concatenate them.
"""

import subprocess
import tempfile
import os
import json

def lossless_style_cut(input_file, output_file, cut_segments):
    """
    Cut video using LosslessCut-style approach:
    1. Extract each keep segment separately  
    2. Concatenate using concat demuxer (lossless)
    
    Args:
        input_file: Path to input video
        output_file: Path to output video
        cut_segments: List of {"start": float, "end": float} segments to REMOVE
    """
    
    # Get video duration
    probe_cmd = [
        'ffprobe', '-v', 'quiet', '-print_format', 'json', 
        '-show_format', input_file
    ]
    result = subprocess.run(probe_cmd, capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    duration = float(data['format']['duration'])
    
    print(f"Video duration: {duration:.2f}s ({duration/60:.1f} minutes)")
    
    # Calculate keep segments (complement of cut segments)
    keep_segments = []
    last_end = 0
    
    # Sort cut segments by start time
    cut_segments.sort(key=lambda x: x['start'])
    
    for cut in cut_segments:
        if last_end < cut['start']:
            keep_segments.append({'start': last_end, 'end': cut['start']})
        last_end = max(last_end, cut['end'])
    
    # Add final segment
    if last_end < duration:
        keep_segments.append({'start': last_end, 'end': duration})
    
    if not keep_segments:
        raise ValueError("No content would remain after cuts!")
    
    print(f"\nKeep segments:")
    total_kept = 0
    for i, seg in enumerate(keep_segments):
        duration_seg = seg['end'] - seg['start']
        total_kept += duration_seg
        print(f"  {i+1}: {seg['start']:.1f}s - {seg['end']:.1f}s ({duration_seg:.1f}s)")
    
    total_removed = sum(cut['end'] - cut['start'] for cut in cut_segments)
    print(f"\nSummary:")
    print(f"  Original: {duration:.1f}s")
    print(f"  Removed: {total_removed:.1f}s")
    print(f"  Final: {total_kept:.1f}s")
    
    # Extract segments using stream copy (lossless)
    temp_files = []
    concat_list_file = None
    
    try:
        print(f"\nExtracting {len(keep_segments)} segments...")
        
        for i, segment in enumerate(keep_segments):
            temp_file = tempfile.NamedTemporaryFile(
                suffix=f'_segment_{i}.ts', 
                delete=False
            )
            temp_files.append(temp_file.name)
            temp_file.close()
            
            # Use input seeking for accuracy
            cmd = [
                'ffmpeg', '-y',
                '-ss', str(segment['start']),        # Seek to start
                '-i', input_file,                    # Input file
                '-t', str(segment['end'] - segment['start']),  # Duration
                '-c', 'copy',                        # Stream copy (lossless)
                '-avoid_negative_ts', 'make_zero',   # Handle timing issues
                '-f', 'mpegts',                      # Use TS format for concat
                temp_file.name
            ]
            
            print(f"  Segment {i+1}/{len(keep_segments)}: {segment['start']:.1f}s - {segment['end']:.1f}s")
            result = subprocess.run(cmd, capture_output=True, check=True)
        
        # Create concat list file
        concat_list_file = tempfile.NamedTemporaryFile(
            mode='w', suffix='_concat.txt', delete=False
        )
        for temp_file in temp_files:
            concat_list_file.write(f"file '{temp_file}'\n")
        concat_list_file.close()
        
        print(f"\nConcatenating segments to: {output_file}")
        
        # Concatenate using concat demuxer (lossless)
        concat_cmd = [
            'ffmpeg', '-y',
            '-f', 'concat',
            '-safe', '0',
            '-i', concat_list_file.name,
            '-c', 'copy',                    # Stream copy (lossless)
            '-avoid_negative_ts', 'make_zero',
            output_file
        ]
        
        subprocess.run(concat_cmd, capture_output=True, check=True)
        
        print("✅ Success! Video processed with lossless quality")
        
        # Verify output
        verify_cmd = [
            'ffprobe', '-v', 'quiet', '-print_format', 'json',
            '-show_format', output_file
        ]
        result = subprocess.run(verify_cmd, capture_output=True, text=True)
        if result.returncode == 0:
            out_data = json.loads(result.stdout)
            out_duration = float(out_data['format']['duration'])
            print(f"Output duration: {out_duration:.1f}s ({out_duration/60:.1f} minutes)")
        
    except subprocess.CalledProcessError as e:
        print(f"❌ FFmpeg error: {e}")
        if e.stderr:
            print(f"Error details: {e.stderr.decode()}")
        raise
    
    finally:
        # Cleanup temporary files
        for temp_file in temp_files:
            try:
                os.unlink(temp_file)
            except OSError:
                pass
        if concat_list_file:
            try:
                os.unlink(concat_list_file.name)
            except OSError:
                pass


def main():
    """Run lossless cutting with updated timestamps."""
    
    # Updated cut segments
    cuts = [
        {"start": 86.0, "end": 94.0},    # 01:26 - 01:34
        {"start": 106.0, "end": 147.0},  # 01:46 - 02:27
        {"start": 221.0, "end": 233.0},  # 03:41 - 03:53
        {"start": 243.0, "end": 266.0},  # 04:03 - 04:26
        {"start": 611.0, "end": 621.0},  # 10:11 - 10:21
        {"start": 895.0, "end": 900.0},  # 14:55 - 15:00
    ]
    
    input_file = '../screen_recording (1).mp4'
    output_file = '../screen_recording_lossless.mp4'
    
    print("🎬 LosslessCut-style video processing")
    print("📍 Using updated timestamps:")
    
    total_removed = sum(cut['end'] - cut['start'] for cut in cuts)
    for i, cut in enumerate(cuts, 1):
        start_min, start_sec = divmod(int(cut['start']), 60)
        end_min, end_sec = divmod(int(cut['end']), 60)
        duration = cut['end'] - cut['start']
        print(f"   {i}. {start_min:02d}:{start_sec:02d} - {end_min:02d}:{end_sec:02d} ({duration:.0f}s)")
    
    print(f"📊 Total to remove: {total_removed:.0f}s ({total_removed/60:.1f} minutes)")
    
    try:
        lossless_style_cut(input_file, output_file, cuts)
    except Exception as e:
        print(f"❌ Error: {e}")
        return False
    
    return True


if __name__ == "__main__":
    main()