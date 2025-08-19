def normalize_cuts(cuts, duration, min_gap_merge, min_segment):
    """
    Normalize a list of cut segments by sorting, merging overlapping/adjacent segments,
    dropping segments shorter than min_segment, and clamping to [0, duration].
    
    Args:
        cuts: List of dicts with 'start' and 'end' keys (seconds)
        duration: Video duration in seconds
        min_gap_merge: Gap threshold for merging adjacent segments
        min_segment: Minimum segment length to keep
    
    Returns:
        List of normalized cut segments
    """
    if not cuts:
        return []
    
    # Convert to list of [start, end] for easier manipulation
    segments = []
    for cut in cuts:
        start = max(0, min(cut['start'], duration))
        end = max(0, min(cut['end'], duration))
        if start < end:
            segments.append([start, end])
    
    if not segments:
        return []
    
    # Sort by start time
    segments.sort(key=lambda x: x[0])
    
    # Merge overlapping and adjacent segments
    merged = [segments[0]]
    for current in segments[1:]:
        last = merged[-1]
        # Check if current overlaps or is within merge gap of last segment
        if current[0] <= last[1] + min_gap_merge:
            # Merge by extending the end of last segment
            merged[-1][1] = max(last[1], current[1])
        else:
            merged.append(current)
    
    # Drop segments shorter than min_segment
    filtered = []
    for segment in merged:
        if segment[1] - segment[0] >= min_segment:
            filtered.append(segment)
    
    # Convert back to dict format
    return [{'start': seg[0], 'end': seg[1]} for seg in filtered]


def compute_keep_ranges(duration, cuts):
    """
    Compute the complement of cut segments to get ranges to keep.
    
    Args:
        duration: Video duration in seconds
        cuts: List of normalized cut segments
    
    Returns:
        List of keep ranges (complement of cuts)
    """
    if not cuts:
        return [{'start': 0, 'end': duration}]
    
    keep_ranges = []
    current_pos = 0
    
    for cut in cuts:
        if current_pos < cut['start']:
            keep_ranges.append({'start': current_pos, 'end': cut['start']})
        current_pos = max(current_pos, cut['end'])
    
    # Add final segment if there's remaining time
    if current_pos < duration:
        keep_ranges.append({'start': current_pos, 'end': duration})
    
    return keep_ranges


def round_to_frame_grid(ranges, fps):
    """
    Snap range boundaries to the nearest frame using FPS to reduce A/V drift.
    
    Args:
        ranges: List of time ranges
        fps: Frames per second
    
    Returns:
        List of ranges with frame-aligned boundaries
    """
    if fps <= 0:
        return ranges
    
    frame_duration = 1.0 / fps
    
    aligned_ranges = []
    for range_dict in ranges:
        # Round to nearest frame boundary
        start_frame = round(range_dict['start'] * fps)
        end_frame = round(range_dict['end'] * fps)
        
        aligned_start = start_frame * frame_duration
        aligned_end = end_frame * frame_duration
        
        # Ensure start < end after alignment
        if aligned_start < aligned_end:
            aligned_ranges.append({'start': aligned_start, 'end': aligned_end})
    
    return aligned_ranges