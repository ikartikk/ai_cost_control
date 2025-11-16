import sqlite3
import json
import os
from typing import List, Dict, Optional
from contextlib import contextmanager


class DB:
    """
    Database handler for storing and retrieving request logs.
    """
    
    def __init__(self, path='requests.db'):
        """
        Initialize database connection.
        
        Args:
            path (str): Path to SQLite database file
        """
        self.path = path
        self.conn = None
        self._connect()
        self._ensure()
    
    def _connect(self):
        """Establish database connection."""
        try:
            self.conn = sqlite3.connect(self.path, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row  # Enable column access by name
        except sqlite3.Error as e:
            raise RuntimeError(f"Failed to connect to database: {str(e)}")
    
    def _ensure(self):
        """Create tables if they don't exist."""
        try:
            cur = self.conn.cursor()
            cur.execute('''
                CREATE TABLE IF NOT EXISTS requests (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    prompt TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    latency_ms INTEGER,
                    token_usage TEXT,
                    cost_estimate REAL,
                    timestamp REAL NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create indexes for better query performance
            cur.execute('''
                CREATE INDEX IF NOT EXISTS idx_timestamp 
                ON requests(timestamp DESC)
            ''')
            
            cur.execute('''
                CREATE INDEX IF NOT EXISTS idx_user_id 
                ON requests(user_id)
            ''')
            
            self.conn.commit()
        except sqlite3.Error as e:
            raise RuntimeError(f"Failed to create tables: {str(e)}")
    
    @contextmanager
    def get_cursor(self):
        """Context manager for database cursor."""
        cur = self.conn.cursor()
        try:
            yield cur
            self.conn.commit()
        except sqlite3.Error as e:
            self.conn.rollback()
            raise RuntimeError(f"Database operation failed: {str(e)}")
        finally:
            cur.close()
    
    def insert_request(self, row: Dict) -> bool:
        """
        Insert a request log into the database.
        
        Args:
            row (dict): Request data containing required fields
            
        Returns:
            bool: True if successful, False otherwise
        """
        required_fields = ['request_id', 'user_id', 'prompt', 'decision', 'latency', 'timestamp']
        
        # Validate required fields
        for field in required_fields:
            if field not in row:
                raise ValueError(f"Missing required field: {field}")
        
        try:
            with self.get_cursor() as cur:
                cur.execute('''
                    INSERT INTO requests 
                    (id, user_id, prompt, decision, latency_ms, token_usage, cost_estimate, timestamp)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    row['request_id'],
                    row['user_id'],
                    row['prompt'],
                    json.dumps(row['decision']),
                    row['latency'],
                    json.dumps(row.get('tokens', {})),
                    row.get('cost_estimate', 0.0),
                    row['timestamp']
                ))
            return True
        except sqlite3.IntegrityError:
            print(f"Request with ID {row['request_id']} already exists")
            return False
        except Exception as e:
            print(f"Failed to insert request: {str(e)}")
            return False
    
    def fetch_all(self, limit: int = 100) -> List[Dict]:
        """
        Fetch all requests from database.
        
        Args:
            limit (int): Maximum number of records to fetch
            
        Returns:
            list: List of request dictionaries
        """
        try:
            with self.get_cursor() as cur:
                cur.execute('''
                    SELECT * FROM requests 
                    ORDER BY timestamp DESC 
                    LIMIT ?
                ''', (limit,))
                rows = cur.fetchall()
            
            result = []
            for r in rows:
                try:
                    result.append({
                        'id': r['id'],
                        'user_id': r['user_id'],
                        'prompt': r['prompt'],
                        'decision': json.loads(r['decision']),
                        'latency_ms': r['latency_ms'],
                        'token_usage': json.loads(r['token_usage']) if r['token_usage'] else {},
                        'cost_estimate': r['cost_estimate'],
                        'timestamp': r['timestamp']
                    })
                except (json.JSONDecodeError, KeyError) as e:
                    print(f"Error parsing row {r['id']}: {str(e)}")
                    continue
            
            return result
        except Exception as e:
            print(f"Failed to fetch requests: {str(e)}")
            return []
    
    def fetch_by_user(self, user_id: str, limit: int = 100) -> List[Dict]:
        """
        Fetch requests for a specific user.
        
        Args:
            user_id (str): User identifier
            limit (int): Maximum number of records
            
        Returns:
            list: List of request dictionaries
        """
        try:
            with self.get_cursor() as cur:
                cur.execute('''
                    SELECT * FROM requests 
                    WHERE user_id = ?
                    ORDER BY timestamp DESC 
                    LIMIT ?
                ''', (user_id, limit))
                rows = cur.fetchall()
            
            result = []
            for r in rows:
                try:
                    result.append({
                        'id': r['id'],
                        'user_id': r['user_id'],
                        'prompt': r['prompt'],
                        'decision': json.loads(r['decision']),
                        'latency_ms': r['latency_ms'],
                        'token_usage': json.loads(r['token_usage']) if r['token_usage'] else {},
                        'cost_estimate': r['cost_estimate'],
                        'timestamp': r['timestamp']
                    })
                except (json.JSONDecodeError, KeyError) as e:
                    print(f"Error parsing row {r['id']}: {str(e)}")
                    continue
            
            return result
        except Exception as e:
            print(f"Failed to fetch user requests: {str(e)}")
            return []
    
    def get_stats(self) -> Dict:
        """
        Get database statistics.
        
        Returns:
            dict: Statistics about stored requests
        """
        try:
            with self.get_cursor() as cur:
                cur.execute('SELECT COUNT(*) as count FROM requests')
                total = cur.fetchone()['count']
                
                cur.execute('SELECT SUM(cost_estimate) as total_cost FROM requests')
                total_cost = cur.fetchone()['total_cost'] or 0.0
                
                cur.execute('SELECT AVG(latency_ms) as avg_latency FROM requests')
                avg_latency = cur.fetchone()['avg_latency'] or 0.0
            
            return {
                'total_requests': total,
                'total_cost': total_cost,
                'avg_latency': avg_latency
            }
        except Exception as e:
            print(f"Failed to get stats: {str(e)}")
            return {}
    
    def delete_old_requests(self, days: int = 30) -> int:
        """
        Delete requests older than specified days.
        
        Args:
            days (int): Number of days to keep
            
        Returns:
            int: Number of deleted records
        """
        try:
            import time
            cutoff = time.time() - (days * 24 * 60 * 60)
            
            with self.get_cursor() as cur:
                cur.execute('DELETE FROM requests WHERE timestamp < ?', (cutoff,))
                deleted = cur.rowcount
            
            return deleted
        except Exception as e:
            print(f"Failed to delete old requests: {str(e)}")
            return 0
    
    def clear_all(self) -> bool:
        """
        Clear all requests from database (use with caution).
        
        Returns:
            bool: True if successful
        """
        try:
            with self.get_cursor() as cur:
                cur.execute('DELETE FROM requests')
            return True
        except Exception as e:
            print(f"Failed to clear database: {str(e)}")
            return False
    
    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()
            self.conn = None
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
    
    def __del__(self):
        """Destructor to ensure connection is closed."""
        self.close()