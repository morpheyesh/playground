# ClickHouse Load Testing

## Quick Start

### 1. Start ClickHouse
```bash
docker-compose up -d
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Run Load Test
```bash
# Basic load test
python load_test.py --concurrency 10 --duration 60

# Advanced load test with test environment setup
python advanced_load_test.py --setup --concurrency 10 --duration 60
```

## Scripts

### Basic Load Test (`load_test.py`)
Simple load testing with configurable concurrency and duration.

### Advanced Load Test (`advanced_load_test.py`)
Comprehensive load testing with:
- Test environment setup
- Query pattern testing (SELECT, INSERT, system queries)
- Merge operation testing
- Background task monitoring
- ClickHouse-specific optimizations

## Options

### Basic Load Test
- `--concurrency`: Number of concurrent workers (default: 10)
- `--duration`: Test duration in seconds (default: 60)
- `--sql-dir`: Directory with SQL files (default: sql)
- `--output`: Save results to JSON file
- `--verbose`: Enable verbose logging

### Advanced Load Test
- All basic options plus:
- `--setup`: Set up test environment with sample data
- `--patterns`: Query patterns to test (mixed, select_only, write_only, system_only)

## Examples
```bash
# Basic high concurrency test
python load_test.py --concurrency 50 --duration 120

# Advanced test with setup
python advanced_load_test.py --setup --concurrency 20 --duration 300 --output results.json

# Test specific query patterns
python advanced_load_test.py --patterns select_only write_only --concurrency 15 --duration 180

# Custom SQL directory
python load_test.py --sql-dir my_queries --concurrency 15 --duration 180
``` 