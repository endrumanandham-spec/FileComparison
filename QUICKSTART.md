# File Comparison Tool - Quick Start Guide

## 5-Minute Setup

### 1. Install Python Requirements
```bash
cd c:\ANANDH\Python\FileComparison

# Install dependencies
pip install -r requirements.txt
```

### 2. Launch the Application
```bash
python -m src.main
```

The GUI window will appear with three sections.

---

## Using the Tool

### Step 1: Load Files
1. Under **"File 1"**, click **"Browse..."**
2. Select your first CSV or Excel file
3. File info will display (rows × columns, format, encoding)
4. Repeat for **"File 2"**
5. Once both files loaded, **"Start Comparison"** button enables

### Step 2: Run Comparison
1. Click the **"Comparison"** tab
2. Choose comparison mode:
   - **Cell-wise** (default): Compare every cell - most thorough
   - **Row-wise**: Find matching/missing rows - good for structural differences
   - **Column-wise**: Find matching/missing columns
3. Adjust options as needed:
   - ✓ **Case Sensitive** - "Yes" ≠ "yes"
   - ✓ **Ignore Whitespace** - Ignore leading/trailing spaces
   - ✓ **Include Headers** - Include column headers in comparison
   - ✓ **Use GPU** - Auto-enabled for large files
4. Click **"Run Comparison"**
5. Results appear in **"Differences"** tab

### Step 3: Review Results
**Differences Tab** shows:
- Row number
- Column name
- Value in File 1
- Value in File 2
- Difference type

**Summary Tab** displays:
- Total differences count
- Breakdown by difference type
- Processing time and GPU info

### Step 4: Run Validation (Optional)
1. Click **"Validation"** tab
2. Check validation types to run (recommended: leave defaults)
3. Click **"Run Validation"**
4. Review errors by severity level

### Step 5: Export Results
1. In **Comparison** or **Validation** tab
2. Click **"Export as CSV"**, **"Export as Excel"**, or **"Export as JSON"**
3. Choose save location
4. Results file created with all details

---

## Example: Comparing Two Customer Lists

**File 1**: `customers_2023.csv`
```
ID,Name,Email,Phone
1,John Smith,john@example.com,555-1234
2,Jane Doe,jane@example.com,555-5678
3,Bob Wilson,bob@example.com,555-9999
```

**File 2**: `customers_2024.csv`
```
ID,Name,Email,Phone
1,John Smith,john@example.com,555-1234
2,Jane Doe,jane.doe@example.com,555-5678
3,Bob Wilson,bob@example.com,555-9999
4,Alice Brown,alice@example.com,555-0000
```

**Expected Comparison Results**:
- Row 2, Column "Email": `jane@example.com` → `jane.doe@example.com`
- Row 4: Missing in File 1 (new customer in 2024)

---

## Common Operations

### Comparing Large Files (>100K rows)
- Tool automatically uses GPU acceleration (if NVIDIA GPU available)
- Check GPU info: **Tools → GPU Information**
- Typical speedup: 5-15x faster than CPU

### Ignoring Minor Formatting Differences
1. Enable **"Ignore Whitespace"**
2. Disable **"Case Sensitive"** (if needed)
3. Run comparison

### Finding New/Deleted Rows
1. Use **"Row-wise"** comparison mode
2. Differences will show:
   - Rows in File 1 only
   - Rows in File 2 only
   - Matching row pairs

### Validating Data Before Comparison
1. Go to **Validation** tab
2. Click **"Run Validation"**
3. Review errors (nulls, duplicates, invalid formats)
4. Fix issues in source files if needed

### Exporting for Analysis
1. After comparison, click **"Export as JSON"** for programmatic access
2. Or **"Export as Excel"** for business analysis
3. Results include metadata (processing time, GPU info, statistics)

---

## Keyboard Shortcuts

| Action | Shortcut |
|--------|----------|
| Clear All | Ctrl+Shift+X |
| GPU Info | Ctrl+I |
| Exit | Ctrl+Q |
| About | F1 |

---

## Troubleshooting

### "Files not loading?"
- Ensure files are CSV (.csv) or Excel (.xlsx)
- Check file permissions (readable)
- Try a smaller file first (test.csv)

### "Comparison running slow?"
- Check if GPU is being used (Tools → GPU Information)
- Enable GPU in comparison options if available
- For very large files (>1M rows), may take several minutes

### "Export failed?"
- Ensure save location is writable
- Try different export format (CSV → Excel)
- Check available disk space

### "GPU not detected?"
- GPU acceleration is optional
- Tool works fine with CPU (just slower)
- Verify NVIDIA GPU with `nvidia-smi` command

---

## Tips for Best Results

1. **Data Preparation**:
   - Ensure consistent column order and names
   - Remove extra blank rows/columns
   - Use consistent data types (all numbers as numbers, etc.)

2. **Comparison Mode Selection**:
   - Cell-wise for accuracy (default)
   - Row-wise for finding new/deleted records
   - Column-wise for schema changes

3. **Validation Before Comparison**:
   - Run validation first to catch data issues
   - Fix critical errors before comparing
   - Use warnings as guidance

4. **Large File Handling**:
   - Files up to 1GB supported (with GPU)
   - CPU-only: ~500MB practical limit
   - Split very large files if needed

5. **Export Strategy**:
   - CSV for universal compatibility
   - Excel for formatting/reports
   - JSON for programmatic processing

---

## Understanding Results

### Difference Types
- **value_mismatch**: Different values in same cell
- **missing_in_file1**: Row/column exists in File 2 only
- **missing_in_file2**: Row/column exists in File 1 only
- **type_mismatch**: Different data types (number vs text)

### Validation Error Types
- **null_value**: Empty/missing cell
- **duplicate_row**: Identical rows found
- **whitespace_issue**: Leading/trailing spaces detected
- **invalid_numeric**: Non-numeric value in numeric column
- **invalid_date**: Date format doesn't match expected
- **case_inconsistency**: Same value with different cases

### GPU Acceleration Benefits
- 100K rows: ~6x faster
- 500K rows: ~10x faster
- 1M+ rows: ~12x faster
- (GPU speedup varies by hardware)

---

## Advanced Usage

### Setting Configuration
Edit `src/config.py` before running:
```python
GPU_ROW_THRESHOLD = 50_000        # Lower for more GPU usage
MAX_FILE_SIZE_MB = 2000           # Increase for larger files
COMPARISON_MODES = [...]          # Add custom modes
```

### Using via Python API
```python
from src.utils.file_loader import FileLoader
from src.core.comparison_engine import ComparisonEngine
from src.core.data_models import ComparisonConfig

file1 = FileLoader.load_file("file1.csv")
file2 = FileLoader.load_file("file2.csv")

config = ComparisonConfig(use_gpu=True)
engine = ComparisonEngine(config)
result = engine.compare(file1, file2)

print(f"Found {result.total_differences} differences")
```

### Custom Validations
```python
from src.core.validation_engine import ValidationEngine

engine = ValidationEngine()
errors = engine.validate_numeric_column(file_data, "Age")
```

---

## Performance Expectations

| Operation | Time (10K rows) | Time (100K rows) | Time (1M rows) |
|-----------|-----------------|------------------|----------------|
| Load CSV | <0.1s | 0.5s | 3s |
| Validate | 0.2s | 1.5s | 15s |
| Compare (CPU) | 0.3s | 2.5s | 25s |
| Compare (GPU) | 0.5s | 0.4s | 2s |
| Export CSV | 0.1s | 0.5s | 5s |

---

## Support & Resources

- **Documentation**: See README.md for detailed features
- **Configuration**: Edit src/config.py for advanced settings
- **Troubleshooting**: See README.md troubleshooting section
- **Issues**: Check logs in file_comparison.log

---

**Happy comparing!** 🚀
