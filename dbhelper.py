import sqlite3
from typing import Any, List, Dict

DB_FILE = "faithledger.db"  # SQLite database file

# ----------------- DB CONNECTION -----------------
def dbconnect() -> sqlite3.Connection:
    return sqlite3.connect(DB_FILE)

# ----------------- SELECT QUERIES -----------------
def getprocess(sql: str, vals: List[Any] = []) -> List[Dict[str, Any]]:
    data = []
    try:
        conn = dbconnect()
        conn.row_factory = sqlite3.Row  
        cursor = conn.cursor()
        cursor.execute(sql, vals)
        rows = cursor.fetchall()
        data = [dict(row) for row in rows]
    except Exception as e:
        print(f"[ERROR getprocess] {e}")
    finally:
        cursor.close()
        conn.close()
    return data

# ----------------- INSERT/UPDATE/DELETE -----------------
def postprocess(sql: str, vals: List[Any] = []) -> bool:
    """Execute insert, update, or delete."""
    try:
        conn = dbconnect()
        cursor = conn.cursor()
        cursor.execute(sql, vals)
        conn.commit()
        return cursor.rowcount > 0
    except Exception as e:
        conn.rollback()
        print(f"[ERROR postprocess] {e}")
        return False
    finally:
        cursor.close()
        conn.close()

# ----------------- CRUD HELPERS -----------------
def addrecord(table: str, **kwargs) -> int:
    """
    Insert a record into the specified table.
    Returns the last inserted row ID, or 0 if failed.
    """
    try:
        import sqlite3
        conn = dbconnect() 
        cursor = conn.cursor()

        keys = list(kwargs.keys())
        vals = list(kwargs.values())
        placeholders = ["?"] * len(keys)
        fields = "`,`".join(keys)

        sql = f"INSERT INTO `{table}`(`{fields}`) VALUES({','.join(placeholders)})"
        cursor.execute(sql, tuple(vals))
        conn.commit()

        last_id = cursor.lastrowid
        conn.close()
        return last_id

    except Exception as e:
        print(f"Error inserting into {table}: {e}")
        print("SQL was:", sql)
        print("Values were:", vals)

        return 0




def deleterecord(table: str, **kwargs) -> bool:
    keys = list(kwargs.keys())
    vals = list(kwargs.values())
    conditions = [f"`{k}`=?" for k in keys]
    sql = f"DELETE FROM `{table}` WHERE {' AND '.join(conditions)}"
    return postprocess(sql, vals)

def updaterecord(table: str, **kwargs) -> bool:
    keys = list(kwargs.keys())
    vals = list(kwargs.values())
    # First key is assumed to be the WHERE condition
    set_fields = [f"`{keys[i]}`=?" for i in range(1, len(keys))]
    sql = f"UPDATE `{table}` SET {','.join(set_fields)} WHERE `{keys[0]}`=?"
    return postprocess(sql, vals[1:] + [vals[0]])

def getrecord(table: str, **kwargs) -> List[Dict[str, Any]]:
    keys = list(kwargs.keys())
    vals = list(kwargs.values())
    conditions = [f"`{k}`=?" for k in keys]
    sql = f"SELECT * FROM `{table}` WHERE {' AND '.join(conditions)}"
    return getprocess(sql, vals)

def getall(table: str, field: str = "id", order: str = "ASC") -> List[Dict[str, Any]]:
    sql = f"SELECT * FROM `{table}` ORDER BY `{field}` {order}"
    return getprocess(sql)


def getall_donations():
    sql = """
    SELECT 
        d.donation_id,
        COALESCE(p.first_name || ' ' || p.last_name, 'N/A') AS parishioner_name,
        COALESCE(c.church_name, 'N/A') AS church_name,
        d.amount,
        d.donation_type,
        d.date,
        d.payment_method
    FROM donation d
    LEFT JOIN parishioner p ON p.parishioner_id = d.parishioner_id
    LEFT JOIN church c ON c.church_id = d.church_id
    ORDER BY d.date DESC
    """
    return getprocess(sql)

def getall_churches():
    sql = """
    SELECT
        c.church_id,
        c.church_name,
        c.location,
        c.contact_info
    FROM church c
    """
    return getprocess(sql)

def getall_parishioners():
    sql ="""
    SELECT
        p.parishioner_id,
        COALESCE(p.first_name || ' ' || p.last_name, 'N/A') AS parishioner_name,
        COALESCE(c.church_name, 'N/A') AS church_name,
        p.email,
        p.phone
    FROM parishioner p
     LEFT JOIN church c ON c.church_id = p.church_id
    """
    return getprocess(sql)



"""
All FOR SEARCHING 

"""
def search_donations(keyword: str):
    sql = """
        SELECT 
            d.amount,
            d.donation_type,
            d.date,
            d.payment_method,
            p.first_name || ' ' || p.last_name AS parishioner_name,
            c.church_name AS church,

        FROM donation d
        LEFT JOIN parishioner p ON p.parishioner_id = d.parishioner_id
        LEFT JOIN church c ON c.church_id = d.church_id
        WHERE 
            parishioner_name LIKE ?
            OR church LIKE ?
            OR d.amount LIKE ?
            OR d.donation_type LIKE ?
            OR d.payment_method LIKE ?

    """

    like = f"%{keyword}%"
    return getprocess(sql, [like, like, like, like, like, like])

