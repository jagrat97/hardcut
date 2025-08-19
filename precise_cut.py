#!/usr/bin/env python3

import subprocess
import sys

def precise_cut():
    """Create video with precise cuts using accurate seeking."""
    
    # Your updated exact timestamps (in seconds)
    remove_segments = [
        (86.0, 94.0),    # 01:26 - 01:34
        (106.0, 147.0),  # 01:46 - 02:27  
        (221.0, 233.0),  # 03:41 - 03:53
        (243.0, 266.0),  # 04:03 - 04:26
        (611.0, 621.0),  # 10:11 - 10:21
        (895.0, 900.0),  # 14:55 - 15:00
    ]
    
    input_file = '../screen_recording (1).mp4'
    output_file = '../screen_recording_precise_updated.mp4'
    
    # Build a single FFmpeg command with precise cutting
    # Use output seeking for precision with re-encoding
    filter_parts = []
    
    for i, (start, end) in enumerate(remove_segments):
        # Create a filter to select everything EXCEPT this time range
        filter_parts.append(f"between(t,{start},{end})")
    
    # Combine all conditions - remove when ANY condition is true
    remove_condition = "+".join(filter_parts)
    
    # Create filter to keep everything where remove condition is FALSE
    video_filter = f"select='not({remove_condition})',setpts=N/FRAME_RATE/TB"
    audio_filter = f"aselect='not({remove_condition})',asetpts=N/SR/TB"
    
    cmd = [
        'ffmpeg', '-y',
        '-i', input_file,
        '-vf', video_filter,
        '-af', audio_filter,
        output_file
    ]
    
    print("Using precise frame-level cutting...")
    print("This will re-encode the video for maximum precision")
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        print("✅ Success! Created screen_recording_precise.mp4")
        
        # Check final duration
        probe_cmd = ['ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_format', output_file]
        probe_result = subprocess.run(probe_cmd, capture_output=True, text=True)
        
        if 'duration' in probe_result.stdout:
            import json
            data = json.loads(probe_result.stdout)
            duration = float(data['format']['duration'])
            original_duration = 899.79
            removed_time = original_duration - duration
            print(f"Original: {original_duration:.2f}s")
            print(f"Final: {duration:.2f}s") 
            print(f"Removed: {removed_time:.2f}s")
            
    else:
        print("❌ Error:", result.stderr)
        # Fallback to segment-based approach
        print("\nTrying segment-based approach...")
        return segment_based_cut()
    
    return True

def segment_based_cut():
    """Fallback: Extract and concatenate specific segments."""
    
    # Updated exact keep ranges  
    keep_ranges = [
        (0, 86),        # Keep 0 to 01:26
        (94, 106),      # Keep 01:34 to 01:46  
        (147, 221),     # Keep 02:27 to 03:41
        (233, 243),     # Keep 03:53 to 04:03
        (266, 611),     # Keep 04:26 to 10:11
        (621, 895),     # Keep 10:21 to 14:55
    ]
    
    input_file = '../screen_recording (1).mp4'
    temp_files = []
    
    try:
        # Extract each segment with high precision
        for i, (start, end) in enumerate(keep_ranges):
            temp_file = f'temp_segment_{i}.mkv'
            temp_files.append(temp_file)
            
            # Use precise seeking with re-encoding
            cmd = [
                'ffmpeg', '-y',
                '-ss', str(start),
                '-i', input_file, 
                '-t', str(end - start),
                '-c:v', 'libx264', '-preset', 'fast',  # Re-encode for precision
                '-c:a', 'aac',
                temp_file
            ]
            
            print(f"Extracting segment {i+1}: {start}s to {end}s")
            result = subprocess.run(cmd, capture_output=True)
            if result.returncode != 0:
                print(f"Failed to extract segment {i+1}")
                return False
        
        # Create concat file
        with open('concat_list.txt', 'w') as f:
            for temp_file in temp_files:
                f.write(f"file '{temp_file}'\n")
        
        # Concatenate all segments
        cmd = [
            'ffmpeg', '-y',
            '-f', 'concat',
            '-safe', '0',
            '-i', 'concat_list.txt',
            '-c', 'copy',
            '../screen_recording_precise_updated.mp4'
        ]
        
        print("Concatenating segments...")
        result = subprocess.run(cmd, capture_output=True)
        
        if result.returncode == 0:
            print("✅ Success! Created screen_recording_precise.mp4")
        else:
            print("❌ Concatenation failed")
            return False
            
    finally:
        # Cleanup
        import os
        for temp_file in temp_files:
            try:
                os.remove(temp_file)
            except:
                pass
        try:
            os.remove('concat_list.txt') 
        except:
            pass
    
    return True

if __name__ == "__main__":
    precise_cut()