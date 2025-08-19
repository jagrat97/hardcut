#!/usr/bin/env python3

import argparse
import sys
import os
import csv
from .ranges import normalize_cuts, compute_keep_ranges, round_to_frame_grid
from .ffmpeg_tools import probe_video, export_from_keep_ranges

# Hard-coded cut segments (edit this list manually)
CUTS = [
    {"start": 86.0, "end": 94.0},    # 01:26 - 01:34
    {"start": 106.0, "end": 147.0},  # 01:46 - 02:27
    {"start": 221.0, "end": 233.0},  # 03:41 - 03:53
    {"start": 243.0, "end": 266.0},  # 04:03 - 04:26
    {"start": 611.0, "end": 621.0},  # 10:11 - 10:21
    {"start": 895.0, "end": 900.0},  # 14:55 - 15:00
]


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Remove hard-coded time ranges from a local video or export LosslessCut-compatible cut list"
    )
    
    parser.add_argument(
        "--input",
        required=True,
        help="Path to input video file"
    )
    
    # Make output optional when exporting to LosslessCut
    parser.add_argument(
        "--output", 
        help="Path to output video file (required when using --use-ffmpeg)"
    )
    
    parser.add_argument(
        "--export-losslesscut",
        metavar="CSVFILE",
        help="Export cut segments to LosslessCut-compatible CSV file instead of processing video"
    )
    
    parser.add_argument(
        "--use-ffmpeg",
        action="store_true",
        help="Use FFmpeg to process video (default behavior when --export-losslesscut is not specified)"
    )
    
    parser.add_argument(
        "--min-gap-merge",
        type=float,
        default=0.5,
        help="Merge cut segments separated by gaps smaller than this (seconds, default: 0.5)"
    )
    
    parser.add_argument(
        "--min-segment",
        type=float,
        default=0.2,
        help="Drop cut segments shorter than this (seconds, default: 0.2)"
    )
    
    parser.add_argument(
        "--reencode",
        action="store_true",
        help="Force re-encode instead of stream copy (FFmpeg mode only)"
    )
    
    return parser.parse_args()


def export_losslesscut_csv(cuts, output_path, duration=None):
    """
    Export cut segments to LosslessCut-compatible CSV format.
    
    Args:
        cuts: List of cut segments with 'start' and 'end' keys
        output_path: Path to output CSV file
        duration: Optional video duration for validation
    """
    try:
        with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            
            # Write header
            writer.writerow(['start', 'end', 'name'])
            
            # Write cut segments
            for i, cut in enumerate(cuts, 1):
                start = cut['start']
                end = cut['end']
                
                # Format timestamps as seconds with 2 decimal places
                start_str = f"{start:.2f}"
                end_str = f"{end:.2f}"
                
                # Create descriptive name
                start_min = int(start // 60)
                start_sec = int(start % 60)
                end_min = int(end // 60)
                end_sec = int(end % 60)
                
                name = f"Cut {i} ({start_min:02d}:{start_sec:02d}-{end_min:02d}:{end_sec:02d})"
                
                writer.writerow([start_str, end_str, name])
        
        print(f"✅ LosslessCut CSV exported to: {output_path}")
        print(f"📊 Exported {len(cuts)} cut segments")
        
        # Calculate total time to be removed
        total_removed = sum(cut['end'] - cut['start'] for cut in cuts)
        print(f"⏱️  Total time to remove: {total_removed:.2f}s ({total_removed/60:.1f} minutes)")
        
        return True
        
    except Exception as e:
        print(f"❌ Error writing CSV file: {e}", file=sys.stderr)
        return False


def main():
    """Main application entry point."""
    args = parse_args()
    
    # Validate arguments
    if args.export_losslesscut and args.use_ffmpeg:
        print("Error: Cannot use both --export-losslesscut and --use-ffmpeg", file=sys.stderr)
        sys.exit(1)
    
    # Default to FFmpeg mode if no export option specified
    use_ffmpeg = args.use_ffmpeg or not args.export_losslesscut
    
    # Validate required arguments based on mode
    if use_ffmpeg and not args.output:
        print("Error: --output is required when using FFmpeg mode", file=sys.stderr)
        sys.exit(1)
    
    # Validate input file exists
    if not os.path.isfile(args.input):
        print(f"Error: Input file does not exist: {args.input}", file=sys.stderr)
        sys.exit(1)
    
    # Validate output directory exists (only for FFmpeg mode)
    if use_ffmpeg:
        output_dir = os.path.dirname(os.path.abspath(args.output))
        if not os.path.isdir(output_dir):
            print(f"Error: Output directory does not exist: {output_dir}", file=sys.stderr)
            sys.exit(1)
    
    try:
        # Handle empty cuts case
        if not CUTS:
            if args.export_losslesscut:
                print("No cuts defined, creating empty CSV file")
                export_losslesscut_csv([], args.export_losslesscut)
                print("\n📋 Instructions:")
                print("   Since no cuts are defined, your video needs no editing!")
                return
            else:
                print("No cuts defined, creating identical copy")
                if args.input == args.output:
                    print("Error: Input and output paths are the same", file=sys.stderr)
                    sys.exit(1)
                
                # Simple copy
                import subprocess
                cmd = ['ffmpeg', '-y', '-i', args.input, '-c', 'copy', args.output]
                subprocess.run(cmd, check=True)
                print(f"Copy completed: {args.output}")
                return
        
        # Probe input video for duration info
        print(f"Probing input video: {args.input}")
        video_info = probe_video(args.input)
        duration = video_info['duration_sec']
        fps = video_info['fps']
        
        print(f"Video duration: {duration:.2f}s ({duration/60:.1f} minutes), FPS: {fps:.2f}")
        
        # Normalize cuts
        print(f"Processing {len(CUTS)} cut segments...")
        normalized_cuts = normalize_cuts(
            CUTS, 
            duration, 
            args.min_gap_merge, 
            args.min_segment
        )
        
        if not normalized_cuts:
            if args.export_losslesscut:
                print("All cuts were filtered out, creating empty CSV file")
                export_losslesscut_csv([], args.export_losslesscut)
                print("\n📋 Instructions:")
                print("   All cuts were too short or outside video duration.")
                print("   Your video needs no editing!")
                return
            else:
                print("All cuts were filtered out, creating identical copy")
                if args.input == args.output:
                    print("Error: Input and output paths are the same", file=sys.stderr)
                    sys.exit(1)
                    
                import subprocess
                cmd = ['ffmpeg', '-y', '-i', args.input, '-c', 'copy', args.output]
                subprocess.run(cmd, check=True)
                print(f"Copy completed: {args.output}")
                return
        
        print(f"✅ Normalized to {len(normalized_cuts)} cut segments")
        
        # Export to LosslessCut CSV
        if args.export_losslesscut:
            success = export_losslesscut_csv(normalized_cuts, args.export_losslesscut, duration)
            
            if success:
                print(f"\n📋 Instructions:")
                print(f"   1. Open your video in LosslessCut: {args.input}")
                print(f"   2. File → Import cut segments → select {args.export_losslesscut}")
                print(f"   3. Review the cut segments (they should appear as red regions)")
                print(f"   4. File → Export → Choose output location")
                print(f"   5. Click Export to get your ad-free video!")
                print(f"\n🎬 Your video will be ~{sum(cut['end'] - cut['start'] for cut in normalized_cuts)/60:.1f} minutes shorter")
            else:
                sys.exit(1)
            return
        
        # FFmpeg processing mode
        # Compute keep ranges
        keep_ranges = compute_keep_ranges(duration, normalized_cuts)
        
        if not keep_ranges:
            print("Error: No content would remain after removing cuts", file=sys.stderr)
            sys.exit(1)
        
        print(f"Computed {len(keep_ranges)} keep ranges")
        
        # Round to frame grid
        keep_ranges = round_to_frame_grid(keep_ranges, fps)
        
        # Filter out zero-length ranges after frame alignment
        keep_ranges = [r for r in keep_ranges if r['end'] > r['start']]
        
        if not keep_ranges:
            print("Error: No content would remain after frame alignment", file=sys.stderr)
            sys.exit(1)
        
        # Calculate total removed time
        total_removed = sum(cut['end'] - cut['start'] for cut in normalized_cuts)
        total_kept = sum(range_dict['end'] - range_dict['start'] for range_dict in keep_ranges)
        
        print(f"\nProcessing summary:")
        print(f"  Original duration: {duration:.2f}s")
        print(f"  Total removed: {total_removed:.2f}s")
        print(f"  Final duration: {total_kept:.2f}s")
        print(f"  Keep ranges: {len(keep_ranges)}")
        
        for i, range_dict in enumerate(keep_ranges):
            print(f"    {i+1}: {range_dict['start']:.2f}s - {range_dict['end']:.2f}s "
                  f"({range_dict['end'] - range_dict['start']:.2f}s)")
        
        # Export video using FFmpeg
        print(f"\nExporting to: {args.output}")
        prefer_copy = not args.reencode
        
        export_from_keep_ranges(
            args.input,
            keep_ranges, 
            args.output,
            prefer_copy=prefer_copy
        )
        
        print("Export completed successfully!")
        
    except KeyboardInterrupt:
        print("\nOperation cancelled by user", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()