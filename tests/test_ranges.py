import pytest
from hardcut.ranges import normalize_cuts, compute_keep_ranges, round_to_frame_grid


class TestNormalizeCuts:
    
    def test_empty_cuts(self):
        """Test with empty cuts list."""
        result = normalize_cuts([], 100.0, 0.5, 0.2)
        assert result == []
    
    def test_basic_sorting(self):
        """Test basic sorting of cuts."""
        cuts = [
            {"start": 30.0, "end": 40.0},
            {"start": 10.0, "end": 20.0}
        ]
        result = normalize_cuts(cuts, 100.0, 0.5, 0.2)
        assert len(result) == 2
        assert result[0]["start"] == 10.0
        assert result[1]["start"] == 30.0
    
    def test_merge_overlapping(self):
        """Test merging overlapping segments."""
        cuts = [
            {"start": 10.0, "end": 20.0},
            {"start": 15.0, "end": 25.0}
        ]
        result = normalize_cuts(cuts, 100.0, 0.5, 0.2)
        assert len(result) == 1
        assert result[0]["start"] == 10.0
        assert result[0]["end"] == 25.0
    
    def test_merge_adjacent_within_gap(self):
        """Test merging segments separated by small gaps."""
        cuts = [
            {"start": 10.0, "end": 20.0},
            {"start": 20.3, "end": 30.0}  # 0.3s gap < 0.5s threshold
        ]
        result = normalize_cuts(cuts, 100.0, 0.5, 0.2)
        assert len(result) == 1
        assert result[0]["start"] == 10.0
        assert result[0]["end"] == 30.0
    
    def test_no_merge_large_gap(self):
        """Test that segments with large gaps are not merged."""
        cuts = [
            {"start": 10.0, "end": 20.0},
            {"start": 21.0, "end": 30.0}  # 1.0s gap > 0.5s threshold
        ]
        result = normalize_cuts(cuts, 100.0, 0.5, 0.2)
        assert len(result) == 2
        assert result[0]["end"] == 20.0
        assert result[1]["start"] == 21.0
    
    def test_drop_short_segments(self):
        """Test dropping segments shorter than min_segment."""
        cuts = [
            {"start": 10.0, "end": 10.1},  # 0.1s < 0.2s threshold
            {"start": 20.0, "end": 30.0}   # 10s > 0.2s threshold
        ]
        result = normalize_cuts(cuts, 100.0, 0.5, 0.2)
        assert len(result) == 1
        assert result[0]["start"] == 20.0
        assert result[0]["end"] == 30.0
    
    def test_clamp_to_duration(self):
        """Test clamping segments to [0, duration]."""
        cuts = [
            {"start": -5.0, "end": 10.0},   # start < 0
            {"start": 20.0, "end": 150.0}  # end > duration
        ]
        result = normalize_cuts(cuts, 100.0, 0.5, 0.2)
        assert len(result) == 2
        assert result[0]["start"] == 0.0
        assert result[0]["end"] == 10.0
        assert result[1]["start"] == 20.0
        assert result[1]["end"] == 100.0
    
    def test_invalid_segments_filtered(self):
        """Test that invalid segments (start >= end) are filtered out."""
        cuts = [
            {"start": 20.0, "end": 10.0},  # start > end
            {"start": 15.0, "end": 15.0},  # start == end
            {"start": 30.0, "end": 40.0}   # valid
        ]
        result = normalize_cuts(cuts, 100.0, 0.5, 0.2)
        assert len(result) == 1
        assert result[0]["start"] == 30.0
        assert result[0]["end"] == 40.0


class TestComputeKeepRanges:
    
    def test_no_cuts(self):
        """Test with no cuts - should return entire duration."""
        result = compute_keep_ranges(100.0, [])
        assert len(result) == 1
        assert result[0]["start"] == 0.0
        assert result[0]["end"] == 100.0
    
    def test_single_cut_at_start(self):
        """Test cut at the beginning."""
        cuts = [{"start": 0.0, "end": 10.0}]
        result = compute_keep_ranges(100.0, cuts)
        assert len(result) == 1
        assert result[0]["start"] == 10.0
        assert result[0]["end"] == 100.0
    
    def test_single_cut_at_end(self):
        """Test cut at the end."""
        cuts = [{"start": 90.0, "end": 100.0}]
        result = compute_keep_ranges(100.0, cuts)
        assert len(result) == 1
        assert result[0]["start"] == 0.0
        assert result[0]["end"] == 90.0
    
    def test_single_cut_in_middle(self):
        """Test cut in the middle."""
        cuts = [{"start": 40.0, "end": 60.0}]
        result = compute_keep_ranges(100.0, cuts)
        assert len(result) == 2
        assert result[0]["start"] == 0.0
        assert result[0]["end"] == 40.0
        assert result[1]["start"] == 60.0
        assert result[1]["end"] == 100.0
    
    def test_multiple_cuts(self):
        """Test multiple cuts."""
        cuts = [
            {"start": 10.0, "end": 20.0},
            {"start": 40.0, "end": 50.0},
            {"start": 80.0, "end": 90.0}
        ]
        result = compute_keep_ranges(100.0, cuts)
        assert len(result) == 4
        assert result[0] == {"start": 0.0, "end": 10.0}
        assert result[1] == {"start": 20.0, "end": 40.0}
        assert result[2] == {"start": 50.0, "end": 80.0}
        assert result[3] == {"start": 90.0, "end": 100.0}
    
    def test_touching_cuts(self):
        """Test cuts that touch each other."""
        cuts = [
            {"start": 10.0, "end": 20.0},
            {"start": 20.0, "end": 30.0}
        ]
        result = compute_keep_ranges(100.0, cuts)
        assert len(result) == 2
        assert result[0] == {"start": 0.0, "end": 10.0}
        assert result[1] == {"start": 30.0, "end": 100.0}
    
    def test_cuts_span_entire_duration(self):
        """Test when cuts span the entire duration."""
        cuts = [{"start": 0.0, "end": 100.0}]
        result = compute_keep_ranges(100.0, cuts)
        assert result == []
    
    def test_cuts_outside_duration(self):
        """Test cuts that extend outside duration (should be handled by normalize_cuts)."""
        cuts = [{"start": 90.0, "end": 110.0}]  # extends past 100
        result = compute_keep_ranges(100.0, cuts)
        assert len(result) == 1
        assert result[0] == {"start": 0.0, "end": 90.0}


class TestRoundToFrameGrid:
    
    def test_empty_ranges(self):
        """Test with empty ranges list."""
        result = round_to_frame_grid([], 30.0)
        assert result == []
    
    def test_zero_fps(self):
        """Test with zero FPS - should return unchanged."""
        ranges = [{"start": 10.5, "end": 20.7}]
        result = round_to_frame_grid(ranges, 0.0)
        assert result == ranges
    
    def test_frame_alignment_30fps(self):
        """Test frame alignment at 30fps."""
        ranges = [{"start": 10.1, "end": 20.9}]
        result = round_to_frame_grid(ranges, 30.0)
        assert len(result) == 1
        # 10.1s -> frame 303 -> 10.1s (303/30)
        # 20.9s -> frame 627 -> 20.9s (627/30)
        assert abs(result[0]["start"] - 10.1) < 0.01
        assert abs(result[0]["end"] - 20.9) < 0.01
    
    def test_frame_alignment_25fps(self):
        """Test frame alignment at 25fps."""
        ranges = [{"start": 1.0, "end": 2.0}]
        result = round_to_frame_grid(ranges, 25.0)
        assert len(result) == 1
        # Should align to exact frame boundaries
        assert result[0]["start"] == 1.0  # frame 25
        assert result[0]["end"] == 2.0    # frame 50
    
    def test_multiple_ranges(self):
        """Test multiple ranges alignment."""
        ranges = [
            {"start": 10.1, "end": 20.9},
            {"start": 30.2, "end": 40.8}
        ]
        result = round_to_frame_grid(ranges, 30.0)
        assert len(result) == 2
        # All should be aligned to frame boundaries
        for r in result:
            assert r["start"] < r["end"]
    
    def test_filter_zero_length_after_alignment(self):
        """Test that zero-length ranges after alignment are filtered."""
        # Create a very small range that becomes zero after rounding
        ranges = [{"start": 10.000, "end": 10.001}]  # 1ms range
        result = round_to_frame_grid(ranges, 30.0)
        # At 30fps, frame duration is ~33.33ms, so this tiny range 
        # should round to the same frame and be filtered out
        assert len(result) == 0
    
    def test_preserve_valid_ranges_after_alignment(self):
        """Test that valid ranges are preserved after alignment."""
        ranges = [{"start": 10.0, "end": 11.0}]  # 1 second range
        result = round_to_frame_grid(ranges, 30.0)
        assert len(result) == 1
        assert result[0]["start"] < result[0]["end"]