#!/usr/bin/env python3

import subprocess
import sys

def create_manual_cuts():
    """Create video with manual FFmpeg command for reliability."""
    
    # Your cut ranges in seconds
    cuts = [
        (86.0, 94.0),    # 01:26 - 01:34
        (106.0, 122.0),  # 01:46 - 02:02  
        (221.0, 229.0),  # 03:41 - 03:49
        (243.0, 262.0),  # 04:03 - 04:22
        (610.0, 620.0),  # 10:10 - 10:20
        (895.0, 900.0),  # 14:55 - 15:00
    ]
    
    # Convert to keep ranges
    keep_ranges = []
    last_end = 0
    duration = 899.79
    
    for start, end in cuts:
        if last_end < start:
            keep_ranges.append((last_end, start))
        last_end = end
    
    # Add final segment if needed
    if last_end < duration:
        keep_ranges.append((last_end, duration))
    
    print("Keep ranges:")
    for i, (start, end) in enumerate(keep_ranges):
        print(f"  {i+1}: {start:.1f}s - {end:.1f}s ({end-start:.1f}s)")
    
    # Build FFmpeg filter complex
    input_specs = []
    filter_inputs = []
    
    for i, (start, end) in enumerate(keep_ranges):
        input_specs.extend(['-ss', str(start), '-t', str(end - start), '-i', '../screen_recording (1).mp4'])
        filter_inputs.append(f'[{i}:v][{i}:a]')
    
    filter_complex = ''.join(filter_inputs) + f'concat=n={len(keep_ranges)}:v=1:a=1[outv][outa]'
    
    cmd = [
        'ffmpeg', '-y'
    ] + input_specs + [
        '-filter_complex', filter_complex,
        '-map', '[outv]',
        '-map', '[outa]',
        '../screen_recording_manual.mp4'
    ]
    
    print(f"\nRunning FFmpeg command...")
    print(" ".join(cmd[:10]) + "...")
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        print("Success! Created screen_recording_manual.mp4")
        
        # Check duration
        probe_cmd = ['ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_format', '../screen_recording_manual.mp4']
        probe_result = subprocess.run(probe_cmd, capture_output=True, text=True)
        
        if 'duration' in probe_result.stdout:
            import json
            data = json.loads(probe_result.stdout)
            duration = float(data['format']['duration'])
            print(f"Final duration: {duration:.2f}s ({duration/60:.1f} minutes)")
        
    else:
        print("Error:", result.stderr)
        return False
    
    return True

if __name__ == "__main__":
    create_manual_cuts()