import pytest
import tempfile
import csv
import os
from hardcut.main import export_losslesscut_csv


class TestCSVExport:
    
    def test_export_empty_cuts(self):
        """Test exporting empty cuts list."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            temp_path = f.name
        
        try:
            result = export_losslesscut_csv([], temp_path)
            assert result is True
            
            # Verify file contents
            with open(temp_path, 'r', newline='') as csvfile:
                reader = csv.reader(csvfile)
                rows = list(reader)
                
            assert len(rows) == 1  # Header only
            assert rows[0] == ['start', 'end', 'name']
            
        finally:
            os.unlink(temp_path)
    
    def test_export_single_cut(self):
        """Test exporting single cut segment."""
        cuts = [{"start": 86.0, "end": 94.0}]
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            temp_path = f.name
        
        try:
            result = export_losslesscut_csv(cuts, temp_path)
            assert result is True
            
            # Verify file contents
            with open(temp_path, 'r', newline='') as csvfile:
                reader = csv.reader(csvfile)
                rows = list(reader)
                
            assert len(rows) == 2  # Header + 1 data row
            assert rows[0] == ['start', 'end', 'name']
            assert rows[1][0] == "86.00"
            assert rows[1][1] == "94.00"
            assert "Cut 1" in rows[1][2]
            assert "01:26-01:34" in rows[1][2]
            
        finally:
            os.unlink(temp_path)
    
    def test_export_multiple_cuts(self):
        """Test exporting multiple cut segments."""
        cuts = [
            {"start": 86.0, "end": 94.0},    # 01:26 - 01:34
            {"start": 106.0, "end": 122.0},  # 01:46 - 02:02
            {"start": 221.0, "end": 229.0},  # 03:41 - 03:49
        ]
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            temp_path = f.name
        
        try:
            result = export_losslesscut_csv(cuts, temp_path, duration=300.0)
            assert result is True
            
            # Verify file contents
            with open(temp_path, 'r', newline='') as csvfile:
                reader = csv.reader(csvfile)
                rows = list(reader)
                
            assert len(rows) == 4  # Header + 3 data rows
            assert rows[0] == ['start', 'end', 'name']
            
            # Check first cut
            assert rows[1][0] == "86.00"
            assert rows[1][1] == "94.00"
            assert "Cut 1 (01:26-01:34)" in rows[1][2]
            
            # Check second cut
            assert rows[2][0] == "106.00"
            assert rows[2][1] == "122.00"
            assert "Cut 2 (01:46-02:02)" in rows[2][2]
            
            # Check third cut
            assert rows[3][0] == "221.00"
            assert rows[3][1] == "229.00"
            assert "Cut 3 (03:41-03:49)" in rows[3][2]
            
        finally:
            os.unlink(temp_path)
    
    def test_export_decimal_precision(self):
        """Test that decimal precision is handled correctly."""
        cuts = [{"start": 86.123, "end": 94.567}]
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            temp_path = f.name
        
        try:
            result = export_losslesscut_csv(cuts, temp_path)
            assert result is True
            
            # Verify file contents
            with open(temp_path, 'r', newline='') as csvfile:
                reader = csv.reader(csvfile)
                rows = list(reader)
                
            assert len(rows) == 2
            assert rows[1][0] == "86.12"  # Rounded to 2 decimal places
            assert rows[1][1] == "94.57"  # Rounded to 2 decimal places
            
        finally:
            os.unlink(temp_path)
    
    def test_export_time_formatting(self):
        """Test that time formatting in names is correct."""
        cuts = [
            {"start": 3661.0, "end": 3665.0},  # 1:01:01 - 1:01:05
            {"start": 125.0, "end": 130.0},    # 2:05 - 2:10
        ]
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            temp_path = f.name
        
        try:
            result = export_losslesscut_csv(cuts, temp_path)
            assert result is True
            
            # Verify file contents
            with open(temp_path, 'r', newline='') as csvfile:
                reader = csv.reader(csvfile)
                rows = list(reader)
                
            # Check time formatting - should be MM:SS format, not HH:MM:SS
            assert "61:01-61:05" in rows[1][2]  # 3661 seconds = 61 minutes 1 second
            assert "02:05-02:10" in rows[2][2]  # 125 seconds = 2 minutes 5 seconds
            
        finally:
            os.unlink(temp_path)
    
    def test_export_file_error_handling(self):
        """Test error handling for file write issues."""
        cuts = [{"start": 86.0, "end": 94.0}]
        
        # Try to write to an invalid path
        invalid_path = "/invalid/path/that/does/not/exist.csv"
        
        result = export_losslesscut_csv(cuts, invalid_path)
        assert result is False
    
    def test_losslesscut_format_compatibility(self):
        """Test that the CSV format is compatible with LosslessCut."""
        cuts = [
            {"start": 12.34, "end": 56.78},
            {"start": 120.0, "end": 145.0},
        ]
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            temp_path = f.name
        
        try:
            result = export_losslesscut_csv(cuts, temp_path)
            assert result is True
            
            # Read and verify exact format
            with open(temp_path, 'r', newline='') as csvfile:
                content = csvfile.read()
            
            lines = content.strip().split('\n')
            assert lines[0].strip() == "start,end,name"
            
            # Verify CSV parsing works correctly
            with open(temp_path, 'r', newline='') as csvfile:
                reader = csv.DictReader(csvfile)
                rows = list(reader)
                
            assert len(rows) == 2
            assert float(rows[0]['start']) == 12.34
            assert float(rows[0]['end']) == 56.78
            assert float(rows[1]['start']) == 120.0
            assert float(rows[1]['end']) == 145.0
            
        finally:
            os.unlink(temp_path)