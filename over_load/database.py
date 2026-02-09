import sqlite3
import os
from datetime import datetime

DB_NAME = "vehicles.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Check if vehicles table exists and get current structure
    cursor.execute("PRAGMA table_info(vehicles)")
    columns = [column[1] for column in cursor.fetchall()]
    
    if not columns:
        # Create new vehicles table with all columns
        cursor.execute('''
            CREATE TABLE vehicles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vehicle_number TEXT UNIQUE,
                driver_name TEXT,
                driver_email TEXT,
                vehicle_image TEXT,
                driver_image TEXT,
                created_date DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        print("✅ New vehicles table created with all columns")
    else:
        # Add missing columns if they don't exist
        if 'vehicle_image' not in columns:
            cursor.execute("ALTER TABLE vehicles ADD COLUMN vehicle_image TEXT")
            print("✅ Added vehicle_image column")
        
        if 'driver_image' not in columns:
            cursor.execute("ALTER TABLE vehicles ADD COLUMN driver_image TEXT")
            print("✅ Added driver_image column")
        
        if 'created_date' not in columns:
            cursor.execute("ALTER TABLE vehicles ADD COLUMN created_date DATETIME")
            cursor.execute("UPDATE vehicles SET created_date = CURRENT_TIMESTAMP WHERE created_date IS NULL")
            print("✅ Added created_date column and filled existing rows")

    # Create penalties table
    cursor.execute("PRAGMA table_info(penalties)")
    penalty_columns = [column[1] for column in cursor.fetchall()]
    
    if not penalty_columns:
        cursor.execute('''
            CREATE TABLE penalties (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vehicle_number TEXT,
                driver_name TEXT,
                driver_email TEXT,
                current_weight INTEGER,
                allowed_weight INTEGER,
                excess_weight INTEGER,
                penalty_amount DECIMAL(10,2),
                penalty_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'PENDING'
            )
        ''')
        print("✅ Penalties table created")

    conn.commit()
    conn.close()

def add_vehicle(vehicle_number, driver_name, driver_email, vehicle_image=None, driver_image=None):
    conn = sqlite3.connect(DB_NAME)
    try:
        conn.execute(
            "INSERT INTO vehicles (vehicle_number, driver_name, driver_email, vehicle_image, driver_image, created_date) VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)",
            (vehicle_number, driver_name, driver_email, vehicle_image, driver_image)
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def get_all_vehicles():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    try:
        cursor.execute("PRAGMA table_info(vehicles)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'created_date' in columns:
            cursor.execute("SELECT * FROM vehicles ORDER BY created_date DESC")
        else:
            cursor.execute("SELECT * FROM vehicles ORDER BY id DESC")
        
        data = cursor.fetchall()
        return data
    except Exception as e:
        print(f"Database error: {e}")
        return []
    finally:
        conn.close()

def get_vehicle_by_number(vehicle_number):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM vehicles WHERE vehicle_number = ?", (vehicle_number,))
        return cursor.fetchone()
    except Exception as e:
        print(f"Database error: {e}")
        return None
    finally:
        conn.close()

def get_vehicle_by_id(vehicle_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM vehicles WHERE id = ?", (vehicle_id,))
        return cursor.fetchone()
    except Exception as e:
        print(f"Database error: {e}")
        return None
    finally:
        conn.close()

def update_vehicle(vehicle_id, vehicle_number, driver_name, driver_email, vehicle_image=None, driver_image=None):
    conn = sqlite3.connect(DB_NAME)
    try:
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(vehicles)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'vehicle_image' in columns and 'driver_image' in columns:
            if vehicle_image and driver_image:
                conn.execute(
                    "UPDATE vehicles SET vehicle_number = ?, driver_name = ?, driver_email = ?, vehicle_image = ?, driver_image = ? WHERE id = ?",
                    (vehicle_number, driver_name, driver_email, vehicle_image, driver_image, vehicle_id)
                )
            else:
                conn.execute(
                    "UPDATE vehicles SET vehicle_number = ?, driver_name = ?, driver_email = ? WHERE id = ?",
                    (vehicle_number, driver_name, driver_email, vehicle_id)
                )
        else:
            conn.execute(
                "UPDATE vehicles SET vehicle_number = ?, driver_name = ?, driver_email = ? WHERE id = ?",
                (vehicle_number, driver_name, driver_email, vehicle_id)
            )
        
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def delete_vehicle(vehicle_id):
    conn = sqlite3.connect(DB_NAME)
    try:
        conn.execute("DELETE FROM vehicles WHERE id = ?", (vehicle_id,))
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()

# Penalty-related functions
def add_penalty(vehicle_number, driver_name, driver_email, current_weight, allowed_weight, excess_weight, penalty_amount):
    conn = sqlite3.connect(DB_NAME)
    try:
        conn.execute(
            "INSERT INTO penalties (vehicle_number, driver_name, driver_email, current_weight, allowed_weight, excess_weight, penalty_amount, penalty_date) VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)",
            (vehicle_number, driver_name, driver_email, current_weight, allowed_weight, excess_weight, penalty_amount)
        )
        conn.commit()
        return True
    except Exception as e:
        print(f"Penalty add error: {e}")
        return False
    finally:
        conn.close()

def get_all_penalties():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM penalties ORDER BY penalty_date DESC")
        return cursor.fetchall()
    except Exception as e:
        print(f"Penalties fetch error: {e}")
        return []
    finally:
        conn.close()

def get_penalties_by_vehicle(vehicle_number):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM penalties WHERE vehicle_number = ? ORDER BY penalty_date DESC", (vehicle_number,))
        return cursor.fetchall()
    except Exception as e:
        print(f"Vehicle penalties fetch error: {e}")
        return []
    finally:
        conn.close()

def get_penalty_summary():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    try:
        # Total penalties per vehicle
        cursor.execute("""
            SELECT vehicle_number, driver_name, COUNT(*) as penalty_count, 
                   SUM(penalty_amount) as total_penalty_amount
            FROM penalties 
            GROUP BY vehicle_number 
            ORDER BY total_penalty_amount DESC
        """)
        vehicle_summary = cursor.fetchall()
        
        # Overall totals
        cursor.execute("SELECT COUNT(*) as total_penalties, SUM(penalty_amount) as grand_total FROM penalties")
        overall_total = cursor.fetchone()
        
        return vehicle_summary, overall_total
    except Exception as e:
        print(f"Penalty summary error: {e}")
        return [], (0, 0)
    finally:
        conn.close()

def update_penalty_status(penalty_id, status):
    conn = sqlite3.connect(DB_NAME)
    try:
        conn.execute("UPDATE penalties SET status = ? WHERE id = ?", (status, penalty_id))
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()
