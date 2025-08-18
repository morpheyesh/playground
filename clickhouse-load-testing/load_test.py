#!/usr/bin/env python3
"""
ClickHouse Load Testing Script

This script performs load testing on a ClickHouse database by executing SQL queries
with configurable concurrency levels over a specified time period.
"""

import asyncio
import argparse
import logging
import os
import random
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any
import clickhouse_driver
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import statistics

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ClickHouseLoadTester:
    def __init__(self, host: str = 'localhost', port: int = 9000, 
                 user: str = 'default', password: str = '', 
                 database: str = 'default'):
        """Initialize the ClickHouse load tester."""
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
            'errors': []
        }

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

        logger.info(f"Loaded {len(self.queries)} queries")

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
            settings={'max_execution_time': 300}  # 5 minutes timeout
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
            'rows_returned': 0
        }

        try:
            client = self.create_connection()
            query_result = client.execute(query_info['query'])
            
            result['duration'] = time.time() - start_time
            result['success'] = True
            result['rows_returned'] = len(query_result) if query_result else 0
            
            logger.debug(f"Query executed successfully in {result['duration']:.3f}s")
            
        except Exception as e:
            result['duration'] = time.time() - start_time
            result['error'] = str(e)
            logger.error(f"Query failed: {e}")
            
        finally:
            if 'client' in locals():
                client.disconnect()

        return result

    def worker(self, worker_id: int, duration: int, stop_event) -> List[Dict[str, Any]]:
        """Worker function that executes queries until the stop event is set."""
        results = []
        end_time = time.time() + duration

        while time.time() < end_time and not stop_event.is_set():
            try:
                query_info = self.get_random_query()
                result = self.execute_query(query_info)
                result['worker_id'] = worker_id
                results.append(result)
                
                # Small delay to prevent overwhelming the database
                time.sleep(0.1)
                
            except Exception as e:
                logger.error(f"Worker {worker_id} error: {e}")
                time.sleep(1)

        return results

    def run_load_test(self, concurrency: int, duration: int) -> Dict[str, Any]:
        """Run the load test with specified concurrency and duration."""
        logger.info(f"Starting load test with {concurrency} concurrent workers for {duration} seconds")
        
        start_time = time.time()
        stop_event = asyncio.Event()
        
        # Use ThreadPoolExecutor for concurrent execution
        with ThreadPoolExecutor(max_workers=concurrency) as executor:
            # Submit tasks for all workers
            future_to_worker = {
                executor.submit(self.worker, i, duration, stop_event): i 
                for i in range(concurrency)
            }
            
            # Collect results
            all_results = []
            for future in as_completed(future_to_worker):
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
        print("CLICKHOUSE LOAD TEST RESULTS")
        print("="*60)
        
        print(f"Total Duration: {self.stats.get('total_duration', 0):.2f} seconds")
        print(f"Total Queries: {self.stats['total_queries']}")
        print(f"Successful Queries: {self.stats['successful_queries']}")
        print(f"Failed Queries: {self.stats['failed_queries']}")
        print(f"Queries per Second: {self.stats.get('queries_per_second', 0):.2f}")
        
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
    parser = argparse.ArgumentParser(description='ClickHouse Load Testing Tool')
    parser.add_argument('--host', default='localhost', help='ClickHouse host')
    parser.add_argument('--port', type=int, default=9000, help='ClickHouse port')
    parser.add_argument('--user', default='default', help='ClickHouse user')
    parser.add_argument('--password', default='', help='ClickHouse password')
    parser.add_argument('--database', default='default', help='ClickHouse database')
    parser.add_argument('--sql-dir', default='sql', help='Directory containing SQL files')
    parser.add_argument('--concurrency', type=int, default=10, help='Number of concurrent workers')
    parser.add_argument('--duration', type=int, default=60, help='Test duration in seconds')
    parser.add_argument('--output', help='Output file for results (JSON)')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose logging')

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    try:
        # Initialize load tester
        tester = ClickHouseLoadTester(
            host=args.host,
            port=args.port,
            user=args.user,
            password=args.password,
            database=args.database
        )

        # Load SQL files
        tester.load_sql_files(args.sql_dir)

        # Run load test
        results = tester.run_load_test(args.concurrency, args.duration)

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