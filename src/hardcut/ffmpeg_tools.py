import json
import subprocess
import sys
import tempfile
import os


def probe_video(path):
    """
    Probe video file to get duration, fps, and stream information.
    
    Args:
        path: Path to video file
    
    Returns:
        Dict with 'duration_sec', 'fps', and 'streams' keys
    """
    try:
        # Use ffprobe to get video information
        cmd = [
            'ffprobe',
            '-v', 'quiet',
            '-print_format', 'json',
            '-show_format',
            '-show_streams',
            path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        data = json.loads(result.stdout)
        
        # Find video stream
        video_stream = None
        for stream in data.get('streams', []):
            if stream.get('codec_type') == 'video':
                video_stream = stream
                break
        
        if not video_stream:
            raise ValueError("No video stream found")
        
        # Get duration from format or video stream
        duration = float(data.get('format', {}).get('duration', 0))
        if duration == 0 and 'duration' in video_stream:
            duration = float(video_stream['duration'])
        
        # Calculate FPS from video stream
        fps = 25.0  # default fallback
        if 'r_frame_rate' in video_stream:
            rate_str = video_stream['r_frame_rate']
            if '/' in rate_str:
                num, den = rate_str.split('/')
                if int(den) != 0:
                    fps = float(num) / float(den)
        elif 'avg_frame_rate' in video_stream:
            rate_str = video_stream['avg_frame_rate']
            if '/' in rate_str:
                num, den = rate_str.split('/')
                if int(den) != 0:
                    fps = float(num) / float(den)
        
        return {
            'duration_sec': duration,
            'fps': fps,
            'streams': data.get('streams', [])
        }
    
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"ffprobe failed: {e.stderr}")
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Failed to parse ffprobe output: {e}")
    except Exception as e:
        raise RuntimeError(f"Error probing video: {e}")


def export_from_keep_ranges(input_path, keep_ranges, output_path, prefer_copy=True):
    """
    Export video using keep ranges, preferring stream copy but falling back to re-encode.
    
    Args:
        input_path: Input video file path
        keep_ranges: List of time ranges to keep
        output_path: Output video file path
        prefer_copy: Whether to prefer stream copy over re-encode
    """
    if not keep_ranges:
        raise ValueError("No content to export (empty keep ranges)")
    
    # If only one range that spans the entire video, use simple copy
    if len(keep_ranges) == 1:
        range_dict = keep_ranges[0]
        if range_dict['start'] == 0:
            # Simple trim from start
            _export_single_segment(input_path, range_dict, output_path, prefer_copy)
            return
    
    # Multiple segments - use concat filter
    if prefer_copy:
        try:
            _export_with_concat_demuxer(input_path, keep_ranges, output_path)
            return
        except subprocess.CalledProcessError:
            print("Warning: Stream copy failed, falling back to re-encode")
    
    # Re-encode approach
    _export_with_concat_filter(input_path, keep_ranges, output_path)


def _export_single_segment(input_path, range_dict, output_path, prefer_copy):
    """Export a single segment using ffmpeg."""
    cmd = ['ffmpeg', '-y', '-i', input_path]
    
    if range_dict['start'] > 0:
        cmd.extend(['-ss', str(range_dict['start'])])
    
    duration = range_dict['end'] - range_dict['start']
    cmd.extend(['-t', str(duration)])
    
    if prefer_copy:
        cmd.extend(['-c', 'copy'])
    
    cmd.append(output_path)
    
    try:
        subprocess.run(cmd, check=True, capture_output=True)
    except subprocess.CalledProcessError as e:
        if prefer_copy:
            print("Warning: Stream copy failed, retrying with re-encode")
            cmd_reencode = [c for c in cmd if c not in ['-c', 'copy']]
            subprocess.run(cmd_reencode, check=True, capture_output=True)
        else:
            raise


def _export_with_concat_demuxer(input_path, keep_ranges, output_path):
    """Export using concat demuxer (stream copy)."""
    # Create temporary files for each segment
    temp_files = []
    concat_list_file = None
    
    try:
        # Extract each segment
        for i, range_dict in enumerate(keep_ranges):
            temp_file = tempfile.NamedTemporaryFile(suffix=f'_segment_{i}.ts', delete=False)
            temp_files.append(temp_file.name)
            temp_file.close()
            
            # Extract segment
            cmd = [
                'ffmpeg', '-y',
                '-ss', str(range_dict['start']),
                '-i', input_path,
                '-t', str(range_dict['end'] - range_dict['start']),
                '-c', 'copy',
                '-f', 'mpegts',  # Use MPEGTS for concat compatibility
                temp_file.name
            ]
            subprocess.run(cmd, check=True, capture_output=True)
        
        # Create concat list file
        concat_list_file = tempfile.NamedTemporaryFile(mode='w', suffix='_concat.txt', delete=False)
        for temp_file in temp_files:
            concat_list_file.write(f"file '{temp_file}'\n")
        concat_list_file.close()
        
        # Concatenate segments
        cmd = [
            'ffmpeg', '-y',
            '-f', 'concat',
            '-safe', '0',
            '-i', concat_list_file.name,
            '-c', 'copy',
            output_path
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        
    finally:
        # Clean up temporary files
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


def _export_with_concat_filter(input_path, keep_ranges, output_path):
    """Export using concat filter (re-encode)."""
    # Build filter complex for concatenating segments
    inputs = []
    filter_parts = []
    
    for i, range_dict in enumerate(keep_ranges):
        inputs.extend([
            '-ss', str(range_dict['start']),
            '-t', str(range_dict['end'] - range_dict['start']),
            '-i', input_path
        ])
        filter_parts.append(f'[{i}:v][{i}:a]')
    
    # Build concat filter
    concat_filter = ''.join(filter_parts) + f'concat=n={len(keep_ranges)}:v=1:a=1[outv][outa]'
    
    cmd = [
        'ffmpeg', '-y'
    ] + inputs + [
        '-filter_complex', concat_filter,
        '-map', '[outv]',
        '-map', '[outa]',
        output_path
    ]
    
    subprocess.run(cmd, check=True, capture_output=True)