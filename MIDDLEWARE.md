# HubLink Gateway Middleware Development Guide

## Overview

You are tasked with creating middleware for the HubLink Gateway application. This middleware processes scan files before they are copied to the data directory. The middleware operates on individual files and can create new files adjacent to the originals.

## System Architecture

### File Processing Flow
1. **Scan Collection**: BLE scans are stored in `/opt/hublink/scans/` (SCAN_DIRECTORY)
2. **Middleware Processing**: If enabled, middleware processes each file individually
3. **Data Copy**: Processed files are copied to `/media/data/` (DATA_DIRECTORY)
4. **Cloud Sync**: Files are uploaded to S3 and posted to API

### Middleware Location
- **Production Path**: `/media/middleware/main.py` (on mounted USB drive)
- **Configuration**: Enable via `"use_middleware": true` in `/media/hublink.json`

## Required Interface

### Function Signature
```python
def process_file(file_path: str) -> Optional[str]:
    """
    Process a single file and optionally create a new file.
    
    Args:
        file_path: Full path to the file to process
        Example: "/opt/hublink/scans/20250128162935/data.bin"
        
    Returns:
        Optional[str]: Path to the new file created, or None if no processing needed
        The new file should be placed adjacent to the original file
        Example: "/opt/hublink/scans/20250128162935/data.csv"
    """
    # Your processing logic here
    return None
```

### Implementation Requirements
1. **Single Function**: Only implement `process_file()` - no other functions needed
2. **File-by-File**: Each file is processed independently
3. **Adjacent Output**: Create new files in the same directory as the original
4. **Error Handling**: Always wrap processing in try/catch blocks
5. **Return Values**: Return the path of the new file, or `None` if no processing needed

## Available Libraries

### Standard Library (Always Available)
```python
# File Operations
import pathlib
import os.path
import glob

# Data Processing
import json
import csv
import struct
import base64
import hashlib
import zlib

# Text Processing
import re
import string
import datetime
import time

# Data Structures
import collections
import itertools
import functools

# Math and Science
import math
import statistics
import random
```

### Third-Party Libraries (Available in Container)
```python
import yaml  # PyYAML==6.0.1
```

## Security Restrictions

### Forbidden Imports (Will Cause Middleware to Fail)
```python
# DO NOT IMPORT THESE:
import os  # (except os.path)
import subprocess
import sys
import importlib
import builtins
import ctypes
import mmap
import socket
import multiprocessing
import shutil
import tempfile
import urllib
import http
import ssl
```

### Execution Limits
- **Timeout**: 30 seconds per file
- **Memory**: Limited to container memory
- **File Access**: Read-only access to original files
- **Network**: No network access allowed
- **Process**: No subprocess creation

## Common Use Cases and Examples

### 1. Binary to CSV Conversion
```python
import struct
import csv

def process_file(file_path: str):
    if not file_path.endswith('.bin'):
        return None
    
    try:
        # Read binary file
        with open(file_path, 'rb') as f:
            data = f.read()
        
        # Process binary data (adjust format based on your .bin structure)
        csv_lines = []
        csv_lines.append("timestamp,value1,value2")  # Header
        
        offset = 0
        while offset < len(data):
            if offset + 8 <= len(data):  # Assuming 8 bytes per record
                timestamp = struct.unpack('<I', data[offset:offset+4])[0]
                value1 = struct.unpack('<f', data[offset+4:offset+8])[0]
                csv_lines.append(f"{timestamp},{value1},0")
                offset += 8
            else:
                break
        
        # Write CSV file adjacent to original
        csv_path = file_path.replace('.bin', '.csv')
        with open(csv_path, 'w', newline='') as f:
            writer = csv.writer(f)
            for line in csv_lines:
                writer.writerow(line.split(','))
        
        return csv_path
        
    except Exception as e:
        print(f"Error processing {file_path}: {e}")
        return None
```

### 2. JSON Data Extraction
```python
import json
import csv

def process_file(file_path: str):
    if not file_path.endswith('.json'):
        return None
    
    try:
        with open(file_path, 'r') as f:
            data = json.load(f)
        
        # Extract specific fields to CSV
        if isinstance(data, dict) and 'data' in data:
            csv_path = file_path.replace('.json', '_extracted.csv')
            with open(csv_path, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['field', 'value'])  # Header
                for key, value in data['data'].items():
                    writer.writerow([key, value])
            
            return csv_path
            
    except Exception as e:
        print(f"Error processing {file_path}: {e}")
        return None
```

### 3. Excel to CSV Conversion (Standard Library)
```python
import zipfile
import xml.etree.ElementTree as ET
import csv

def process_file(file_path: str):
    if not file_path.endswith('.xlsx'):
        return None
    
    try:
        # Extract data from Excel file using standard library
        with zipfile.ZipFile(file_path, 'r') as zip_file:
            # Read shared strings
            shared_strings = {}
            try:
                with zip_file.open('xl/sharedStrings.xml') as f:
                    tree = ET.parse(f)
                    root = tree.getroot()
                    for i, si in enumerate(root.findall('.//{*}si')):
                        text_elements = si.findall('.//{*}t')
                        shared_strings[i] = ''.join(t.text or '' for t in text_elements)
            except:
                pass  # No shared strings
            
            # Read the first worksheet
            with zip_file.open('xl/worksheets/sheet1.xml') as f:
                tree = ET.parse(f)
                root = tree.getroot()
                
                rows = []
                for row in root.findall('.//{*}row'):
                    row_data = []
                    for cell in row.findall('.//{*}c'):
                        value = cell.find('.//{*}v')
                        if value is not None and value.text:
                            cell_value = value.text
                            # Check if it's a shared string
                            if cell.get('t') == 's':
                                cell_value = shared_strings.get(int(cell_value), cell_value)
                            row_data.append(cell_value)
                        else:
                            row_data.append('')
                    if row_data:  # Only add non-empty rows
                        rows.append(row_data)
        
        # Write to CSV
        csv_path = file_path.replace('.xlsx', '.csv')
        with open(csv_path, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerows(rows)
        
        return csv_path
        
    except Exception as e:
        print(f"Error processing {file_path}: {e}")
        return None
```

### 4. Data Validation and Cleaning
```python
import csv
import re

def process_file(file_path: str):
    if not file_path.endswith('.csv'):
        return None
    
    try:
        # Read and validate CSV
        with open(file_path, 'r') as f:
            reader = csv.reader(f)
            rows = list(reader)
        
        if len(rows) > 1:  # Has data beyond header
            # Clean and validate data
            cleaned_rows = []
            for i, row in enumerate(rows):
                if i == 0:  # Keep header
                    cleaned_rows.append(row)
                else:
                    # Clean each cell (remove extra whitespace, validate format)
                    cleaned_row = []
                    for cell in row:
                        cleaned_cell = cell.strip()
                        # Add your validation logic here
                        cleaned_row.append(cleaned_cell)
                    cleaned_rows.append(cleaned_row)
            
            # Write cleaned CSV
            cleaned_path = file_path.replace('.csv', '_cleaned.csv')
            with open(cleaned_path, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerows(cleaned_rows)
            
            return cleaned_path
            
    except Exception as e:
        print(f"Error processing {file_path}: {e}")
        return None
```

## Development Guidelines

### Error Handling
```python
def process_file(file_path: str):
    try:
        # Your processing logic here
        return output_path
    except Exception as e:
        print(f"Error processing {file_path}: {e}")
        return None  # Always return None on error
```

### File Naming Conventions
- Use descriptive names for output files
- Include original filename in output name
- Use appropriate extensions (.csv, .json, .txt, etc.)
- Examples:
  - `data.bin` → `data.csv`
  - `sensor.json` → `sensor_extracted.csv`
  - `raw.csv` → `raw_cleaned.csv`

### Performance Considerations
- Process files efficiently (avoid loading entire large files into memory)
- Use streaming for large files when possible
- Consider using generators for memory efficiency
- Keep processing time under 30 seconds per file

### Testing Your Middleware
1. Create test files in the scan directory
2. Enable middleware in `/media/hublink.json`
3. Restart the container
4. Check logs for middleware execution
5. Verify output files are created correctly

## Deployment Instructions

### 1. Create Middleware File
Create `/media/middleware/main.py` with your implementation:
```python
def process_file(file_path: str):
    # Your processing logic here
    return None
```

### 2. Enable Middleware
Add to `/media/hublink.json`:
```json
{
  "secret_url": "...",
  "gateway_name": "...",
  "do_advertise": false,
  "use_middleware": true
}
```

### 3. Deploy
- Restart the Docker container to pick up changes
- Check logs for middleware loading and execution
- Monitor for any errors or issues

## Troubleshooting

### Common Issues
1. **Middleware not loading**: Check file permissions and syntax
2. **Import errors**: Verify only allowed modules are imported
3. **Timeout errors**: Optimize processing for large files
4. **File not found**: Ensure middleware handles missing files gracefully

### Debug Output
Use `print()` statements for debugging - they will appear in the container logs:
```python
def process_file(file_path: str):
    print(f"Processing file: {file_path}")
    # Your logic here
    print(f"Created output: {output_path}")
    return output_path
```

## Summary

Your middleware should:
- ✅ Implement only the `process_file(file_path: str)` function
- ✅ Process files individually and return new file paths
- ✅ Use only allowed libraries (standard library + PyYAML)
- ✅ Handle errors gracefully and return `None` on failure
- ✅ Create output files adjacent to input files
- ✅ Complete processing within 30 seconds per file

The middleware system provides a clean, secure, and flexible way to add custom file processing to the HubLink Gateway without affecting the core application functionality.
