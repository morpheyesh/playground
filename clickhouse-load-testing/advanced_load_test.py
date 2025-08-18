#!/usr/bin/env python3
"""
Advanced ClickHouse Load Testing Script

This script includes ClickHouse-specific load testing patterns:
- Different query types (SELECT, INSERT, ALTER)
- Merge operation testing
- Background task monitoring
- Connection pool testing
- Memory pressure testing
"""

import asyncio
import argparse
import logging
import os
import random
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional
import clickhouse_driver
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import statistics
import threading

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class AdvancedClickHouseLoadTester:
    def __init__(self, host: str = 'localhost', port: int = 9000, 
                 user: str = 'default', password: str = '', 
                 database: str = 'default'):
        """Initialize the advanced ClickHouse load tester."""
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.database = database
        self.sql_files = []
        self.queries = []
        self.stats = {
            'total_queries': 0,
            'successful_queries': 0,
            'failed_queries': 0,
            'query_times': [],
            'errors': [],
            'query_types': {},
            'merge_operations': 0,
            'background_tasks': 0
        }
        self.test_tables = []
        self.lock = threading.Lock()

    def setup_test_environment(self) -> None:
        """Set up test tables and data for load testing."""
        logger.info("Setting up test environment...")
        
        client = self.create_connection()
        
        try:
            # Create test table for load testing
            create_table_sql = """
            CREATE TABLE IF NOT EXISTS load_test_table (
                id UInt64,
                timestamp DateTime,
                value Float64,
                text String,
                category UInt8
            ) ENGINE = MergeTree()
            PARTITION BY toYYYYMM(timestamp)
            ORDER BY (timestamp, id)
            SETTINGS index_granularity = 8192
            """
            
            client.execute(create_table_sql)
            logger.info("Created load_test_table")
            
            # Insert some test data
            test_data = []
            for i in range(10000):
                test_data.append((
                    i,
                    datetime.now() - timedelta(hours=random.randint(0, 720)),
                    random.random() * 1000,
                    f"test_string_{i}",
                    random.randint(1, 10)
                ))
            
            client.execute(
                "INSERT INTO load_test_table (id, timestamp, value, text, category) VALUES",
                test_data
            )
            logger.info(f"Inserted {len(test_data)} test rows")
            
            # Create additional test tables for different scenarios
            self._create_wide_table(client)
            self._create_aggregating_table(client)
            
        except Exception as e:
            logger.error(f"Error setting up test environment: {e}")
        finally:
            client.disconnect()

    def _create_wide_table(self, client: clickhouse_driver.Client) -> None:
        """Create a wide table for testing column-oriented storage."""
        create_wide_table_sql = """
        CREATE TABLE IF NOT EXISTS wide_test_table (
            id UInt64,
            timestamp DateTime,
            col1 Float64,
            col2 Float64,
            col3 Float64,
            col4 Float64,
            col5 Float64,
            col6 Float64,
            col7 Float64,
            col8 Float64,
            col9 Float64,
            col10 Float64
        ) ENGINE = MergeTree()
        PARTITION BY toYYYYMM(timestamp)
        ORDER BY (timestamp, id)
        """
        
        client.execute(create_wide_table_sql)
        
        # Insert wide table data
        wide_data = []
        for i in range(5000):
            wide_data.append((
                i,
                datetime.now() - timedelta(hours=random.randint(0, 360)),
                random.random() * 100,
                random.random() * 100,
                random.random() * 100,
                random.random() * 100,
                random.random() * 100,
                random.random() * 100,
                random.random() * 100,
                random.random() * 100,
                random.random() * 100,
                random.random() * 100
            ))
        
        client.execute(
            "INSERT INTO wide_test_table VALUES",
            wide_data
        )
        logger.info("Created and populated wide_test_table")

    def _create_aggregating_table(self, client: clickhouse_driver.Client) -> None:
        """Create an aggregating table for testing aggregation queries."""
        create_agg_table_sql = """
        CREATE TABLE IF NOT EXISTS agg_test_table (
            category UInt8,
            value_sum SimpleAggregateFunction(sum, Float64),
            value_count SimpleAggregateFunction(count, Float64),
            value_avg SimpleAggregateFunction(avg, Float64)
        ) ENGINE = AggregatingMergeTree()
        PARTITION BY category
        ORDER BY category
        """
        
        client.execute(create_agg_table_sql)
        logger.info("Created agg_test_table")

    def load_sql_files(self, sql_dir: str) -> None:
        """Load SQL queries from all .sql files in the specified directory."""
        sql_path = Path(sql_dir)
        if not sql_path.exists():
            raise FileNotFoundError(f"SQL directory not found: {sql_dir}")

        self.sql_files = list(sql_path.glob("*.sql"))
        if not self.sql_files:
            raise ValueError(f"No .sql files found in {sql_dir}")

        logger.info(f"Found {len(self.sql_files)} SQL files")

        # Load all queries
        for sql_file in self.sql_files:
            try:
                with open(sql_file, 'r') as f:
                    content = f.read().strip()
                    if content:
                        self.queries.append({
                            'file': sql_file.name,
                            'query': content
                        })
            except Exception as e:
                logger.error(f"Error reading {sql_file}: {e}")

        # Add ClickHouse-specific test queries
        self._add_clickhouse_specific_queries()
        
        logger.info(f"Loaded {len(self.queries)} queries")

    def _add_clickhouse_specific_queries(self) -> None:
        """Add ClickHouse-specific queries for comprehensive testing."""
        clickhouse_queries = [
            # Basic queries
            {
                'file': 'clickhouse_basic.sql',
                'query': 'SELECT count() FROM load_test_table'
            },
            {
                'file': 'clickhouse_aggregation.sql',
                'query': '''
                SELECT 
                    category,
                    count() as count,
                    avg(value) as avg_value,
                    sum(value) as sum_value
                FROM load_test_table 
                GROUP BY category 
                ORDER BY category
                '''
            },
            {
                'file': 'clickhouse_window.sql',
                'query': '''
                SELECT 
                    id,
                    value,
                    category,
                    avg(value) OVER (PARTITION BY category) as category_avg
                FROM load_test_table 
                ORDER BY category, value DESC
                LIMIT 100
                '''
            },
            {
                'file': 'clickhouse_join.sql',
                'query': '''
                SELECT 
                    l.category,
                    count() as count,
                    avg(l.value) as avg_value,
                    avg(w.col1) as avg_col1
                FROM load_test_table l
                JOIN wide_test_table w ON l.id = w.id
                GROUP BY l.category
                '''
            },
            {
                'file': 'clickhouse_merge.sql',
                'query': 'OPTIMIZE TABLE load_test_table FINAL'
            },
            {
                'file': 'clickhouse_background.sql',
                'query': 'SELECT * FROM system.background_pool_tasks LIMIT 10'
            },
            {
                'file': 'clickhouse_memory.sql',
                'query': '''
                SELECT 
                    metric,
                    value
                FROM system.metrics 
                WHERE metric LIKE '%memory%' OR metric LIKE '%cache%'
                '''
            },
            {
                'file': 'clickhouse_parts.sql',
                'query': '''
                SELECT 
                    database,
                    table,
                    partition,
                    name,
                    rows,
                    bytes_on_disk
                FROM system.parts 
                WHERE active
                ORDER BY bytes_on_disk DESC
                LIMIT 10
                '''
            }
        ]
        
        self.queries.extend(clickhouse_queries)

    def get_random_query(self) -> Dict[str, str]:
        """Get a random query from the loaded queries."""
        if not self.queries:
            raise ValueError("No queries loaded")
        return random.choice(self.queries)

    def create_connection(self) -> clickhouse_driver.Client:
        """Create a new ClickHouse connection."""
        return clickhouse_driver.Client(
            host=self.host,
            port=self.port,
            user=self.user,
            password=self.password,
            database=self.database,
            settings={
                'max_execution_time': 300,
                'max_memory_usage': 1073741824,  # 1GB per query
                'max_threads': 8
            }
        )

    def execute_query(self, query_info: Dict[str, str]) -> Dict[str, Any]:
        """Execute a single query and return timing information."""
        start_time = time.time()
        result = {
            'query_file': query_info['file'],
            'query': query_info['query'][:100] + '...' if len(query_info['query']) > 100 else query_info['query'],
            'start_time': start_time,
            'duration': 0,
            'success': False,
            'error': None,
            'rows_returned': 0,
            'query_type': self._classify_query(query_info['query'])
        }

        try:
            client = self.create_connection()
            query_result = client.execute(query_info['query'])
            
            result['duration'] = time.time() - start_time
            result['success'] = True
            result['rows_returned'] = len(query_result) if query_result else 0
            
            # Track query type statistics
            with self.lock:
                query_type = result['query_type']
                self.stats['query_types'][query_type] = self.stats['query_types'].get(query_type, 0) + 1
                
                # Track special operations
                if 'OPTIMIZE' in query_info['query'].upper():
                    self.stats['merge_operations'] += 1
                elif 'background' in query_info['query'].lower():
                    self.stats['background_tasks'] += 1
            
            logger.debug(f"Query executed successfully in {result['duration']:.3f}s")
            
        except Exception as e:
            result['duration'] = time.time() - start_time
            result['error'] = str(e)
            logger.error(f"Query failed: {e}")
            
        finally:
            if 'client' in locals():
                client.disconnect()

        return result

    def _classify_query(self, query: str) -> str:
        """Classify the type of query."""
        query_upper = query.upper().strip()
        
        if query_upper.startswith('SELECT'):
            return 'SELECT'
        elif query_upper.startswith('INSERT'):
            return 'INSERT'
        elif query_upper.startswith('UPDATE'):
            return 'UPDATE'
        elif query_upper.startswith('DELETE'):
            return 'DELETE'
        elif query_upper.startswith('ALTER'):
            return 'ALTER'
        elif query_upper.startswith('CREATE'):
            return 'CREATE'
        elif query_upper.startswith('DROP'):
            return 'DROP'
        elif query_upper.startswith('OPTIMIZE'):
            return 'OPTIMIZE'
        else:
            return 'OTHER'

    def worker(self, worker_id: int, duration: int, stop_event, query_pattern: str = 'mixed') -> List[Dict[str, Any]]:
        """Worker function that executes queries with different patterns."""
        results = []
        end_time = time.time() + duration

        while time.time() < end_time and not stop_event.is_set():
            try:
                # Choose query based on pattern
                if query_pattern == 'select_only':
                    query_info = self._get_select_query()
                elif query_pattern == 'write_only':
                    query_info = self._get_write_query()
                elif query_pattern == 'system_only':
                    query_info = self._get_system_query()
                else:
                    query_info = self.get_random_query()
                
                result = self.execute_query(query_info)
                result['worker_id'] = worker_id
                result['pattern'] = query_pattern
                results.append(result)
                
                # Adaptive delay based on query type
                delay = self._get_adaptive_delay(result['query_type'])
                time.sleep(delay)
                
            except Exception as e:
                logger.error(f"Worker {worker_id} error: {e}")
                time.sleep(1)

        return results

    def _get_select_query(self) -> Dict[str, str]:
        """Get a SELECT query."""
        select_queries = [q for q in self.queries if self._classify_query(q['query']) == 'SELECT']
        return random.choice(select_queries) if select_queries else self.get_random_query()

    def _get_write_query(self) -> Dict[str, str]:
        """Get a write query (INSERT, UPDATE, DELETE)."""
        write_queries = [q for q in self.queries if self._classify_query(q['query']) in ['INSERT', 'UPDATE', 'DELETE']]
        return random.choice(write_queries) if write_queries else self.get_random_query()

    def _get_system_query(self) -> Dict[str, str]:
        """Get a system query."""
        system_queries = [q for q in self.queries if 'system.' in q['query'].lower()]
        return random.choice(system_queries) if system_queries else self.get_random_query()

    def _get_adaptive_delay(self, query_type: str) -> float:
        """Get adaptive delay based on query type."""
        delays = {
            'SELECT': 0.05,
            'INSERT': 0.1,
            'UPDATE': 0.2,
            'DELETE': 0.2,
            'ALTER': 0.5,
            'OPTIMIZE': 1.0,
            'OTHER': 0.1
        }
        return delays.get(query_type, 0.1)

    def run_advanced_load_test(self, concurrency: int, duration: int, 
                             patterns: List[str] = None) -> Dict[str, Any]:
        """Run advanced load test with different query patterns."""
        if patterns is None:
            patterns = ['mixed']
        
        logger.info(f"Starting advanced load test with {concurrency} concurrent workers for {duration} seconds")
        logger.info(f"Query patterns: {patterns}")
        
        start_time = time.time()
        stop_event = asyncio.Event()
        
        # Distribute workers across patterns
        workers_per_pattern = concurrency // len(patterns)
        remaining_workers = concurrency % len(patterns)
        
        with ThreadPoolExecutor(max_workers=concurrency) as executor:
            futures = []
            
            for i, pattern in enumerate(patterns):
                pattern_workers = workers_per_pattern + (1 if i < remaining_workers else 0)
                for j in range(pattern_workers):
                    future = executor.submit(self.worker, len(futures), duration, stop_event, pattern)
                    futures.append(future)
            
            # Collect results
            all_results = []
            for future in as_completed(futures):
                try:
                    worker_results = future.result()
                    all_results.extend(worker_results)
                except Exception as e:
                    logger.error(f"Worker failed: {e}")

        end_time = time.time()
        actual_duration = end_time - start_time

        # Process results
        self.process_results(all_results, actual_duration)
        
        return self.stats

    def process_results(self, results: List[Dict[str, Any]], duration: float) -> None:
        """Process and aggregate test results."""
        self.stats['total_queries'] = len(results)
        self.stats['successful_queries'] = len([r for r in results if r['success']])
        self.stats['failed_queries'] = len([r for r in results if not r['success']])
        self.stats['query_times'] = [r['duration'] for r in results if r['success']]
        self.stats['errors'] = [r['error'] for r in results if not r['success']]
        self.stats['total_duration'] = duration
        self.stats['queries_per_second'] = self.stats['total_queries'] / duration if duration > 0 else 0

    def print_results(self) -> None:
        """Print formatted test results."""
        print("\n" + "="*60)
        print("ADVANCED CLICKHOUSE LOAD TEST RESULTS")
        print("="*60)
        
        print(f"Total Duration: {self.stats.get('total_duration', 0):.2f} seconds")
        print(f"Total Queries: {self.stats['total_queries']}")
        print(f"Successful Queries: {self.stats['successful_queries']}")
        print(f"Failed Queries: {self.stats['failed_queries']}")
        print(f"Queries per Second: {self.stats.get('queries_per_second', 0):.2f}")
        
        print(f"\nQuery Type Distribution:")
        for query_type, count in sorted(self.stats['query_types'].items(), key=lambda x: x[1], reverse=True):
            percentage = (count / self.stats['total_queries']) * 100
            print(f"  {query_type}: {count} ({percentage:.1f}%)")
        
        print(f"\nSpecial Operations:")
        print(f"  Merge Operations: {self.stats['merge_operations']}")
        print(f"  Background Tasks: {self.stats['background_tasks']}")
        
        if self.stats['query_times']:
            print(f"\nResponse Time Statistics:")
            print(f"  Average: {statistics.mean(self.stats['query_times']):.3f}s")
            print(f"  Median: {statistics.median(self.stats['query_times']):.3f}s")
            print(f"  Min: {min(self.stats['query_times']):.3f}s")
            print(f"  Max: {max(self.stats['query_times']):.3f}s")
            print(f"  95th Percentile: {statistics.quantiles(self.stats['query_times'], n=20)[18]:.3f}s")
        
        if self.stats['errors']:
            print(f"\nError Summary:")
            error_counts = {}
            for error in self.stats['errors']:
                error_counts[error] = error_counts.get(error, 0) + 1
            
            for error, count in sorted(error_counts.items(), key=lambda x: x[1], reverse=True)[:5]:
                print(f"  {count}x: {error[:100]}...")

    def save_results(self, filename: str) -> None:
        """Save results to a JSON file."""
        with open(filename, 'w') as f:
            json.dump(self.stats, f, indent=2, default=str)
        logger.info(f"Results saved to {filename}")


def main():
    parser = argparse.ArgumentParser(description='Advanced ClickHouse Load Testing Tool')
    parser.add_argument('--host', default='localhost', help='ClickHouse host')
    parser.add_argument('--port', type=int, default=9000, help='ClickHouse port')
    parser.add_argument('--user', default='default', help='ClickHouse user')
    parser.add_argument('--password', default='', help='ClickHouse password')
    parser.add_argument('--database', default='default', help='ClickHouse database')
    parser.add_argument('--sql-dir', default='sql', help='Directory containing SQL files')
    parser.add_argument('--concurrency', type=int, default=10, help='Number of concurrent workers')
    parser.add_argument('--duration', type=int, default=60, help='Test duration in seconds')
    parser.add_argument('--patterns', nargs='+', default=['mixed'], 
                       choices=['mixed', 'select_only', 'write_only', 'system_only'],
                       help='Query patterns to test')
    parser.add_argument('--setup', action='store_true', help='Set up test environment')
    parser.add_argument('--output', help='Output file for results (JSON)')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose logging')

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    try:
        # Initialize load tester
        tester = AdvancedClickHouseLoadTester(
            host=args.host,
            port=args.port,
            user=args.user,
            password=args.password,
            database=args.database
        )

        # Set up test environment if requested
        if args.setup:
            tester.setup_test_environment()

        # Load SQL files
        tester.load_sql_files(args.sql_dir)

        # Run load test
        results = tester.run_advanced_load_test(args.concurrency, args.duration, args.patterns)

        # Print results
        tester.print_results()

        # Save results if output file specified
        if args.output:
            tester.save_results(args.output)

    except Exception as e:
        logger.error(f"Load test failed: {e}")
        return 1

    return 0


if __name__ == '__main__':
    exit(main()) 