import os, sqlite3, secrets, hashlib
from pathlib import Path
from contextlib import contextmanager
ROOT=Path(__file__).resolve().parent
DB=Path(os.environ.get('HANDOVER_DB', str(ROOT/'handover.db')))
DEMO=os.environ.get("HANDOVER_DEMO")=="1"
SECURE=os.environ.get("HANDOVER_SECURE_COOKIE")=="1"
FIELDS={'responsibilities':'Role responsibilities','procedures':'Operational procedures','contacts':'Important contacts','resources':'Essential resources / document links','lessons':'Lessons learned'}
DEMO_USERS=[('outgoing','Outgoing lead','outgoing'),('successor','Incoming lead','successor'),('admin','Administrator','admin')]

def password_hash(pw,salt): return hashlib.pbkdf2_hmac('sha256',pw.encode(),bytes.fromhex(salt),160000).hex()
@contextmanager
def db():
    con=sqlite3.connect(DB,timeout=10); con.row_factory=sqlite3.Row; con.execute('PRAGMA foreign_keys=ON')
    try:
        with con: yield con
    finally: con.close()

def init_db():
    DB.parent.mkdir(parents=True,exist_ok=True)
    with db() as c:
        c.execute('PRAGMA journal_mode=WAL')
        c.executescript('''CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE, name TEXT, role TEXT, salt TEXT, password TEXT);
        CREATE TABLE IF NOT EXISTS handovers(id INTEGER PRIMARY KEY,title TEXT NOT NULL,organization TEXT NOT NULL,owner INTEGER REFERENCES users(id),successor INTEGER REFERENCES users(id),responsibilities TEXT DEFAULT '',procedures TEXT DEFAULT '',contacts TEXT DEFAULT '',resources TEXT DEFAULT '',lessons TEXT DEFAULT '',status TEXT DEFAULT 'draft',created TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY,handover_id INTEGER REFERENCES handovers(id),title TEXT NOT NULL,due TEXT,priority TEXT,dependency TEXT,done INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,handover_id INTEGER REFERENCES handovers(id),actor TEXT,action TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY);''')
        c.executescript("""CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY,user_id INTEGER REFERENCES users(id),csrf TEXT NOT NULL,expires REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS attempts(ip TEXT NOT NULL,created REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS attachments(id INTEGER PRIMARY KEY,handover_id INTEGER NOT NULL REFERENCES handovers(id),filename TEXT NOT NULL,content BLOB NOT NULL,created TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE INDEX IF NOT EXISTS idx_owner ON handovers(owner);
        CREATE INDEX IF NOT EXISTS idx_successor ON handovers(successor);
        CREATE INDEX IF NOT EXISTS idx_tasks ON tasks(handover_id);
        CREATE INDEX IF NOT EXISTS idx_audit ON audit(handover_id);
        CREATE INDEX IF NOT EXISTS idx_attachments ON attachments(handover_id);
        CREATE INDEX IF NOT EXISTS idx_attempts ON attempts(ip,created);
        CREATE INDEX IF NOT EXISTS idx_sessions_expiry ON sessions(expires);""")
        if DEMO and not c.execute("SELECT 1 FROM meta WHERE key='seeded'").fetchone():
            for username,name,role in DEMO_USERS:
                salt=secrets.token_hex(16); c.execute('INSERT INTO users(username,name,role,salt,password) VALUES(?,?,?,?,?)',(username,name,role,salt,password_hash('Demo123!',salt)))
            owner=c.execute("SELECT id FROM users WHERE username='outgoing'").fetchone()[0]; successor=c.execute("SELECT id FROM users WHERE username='successor'").fetchone()[0]
            hid=c.execute('INSERT INTO handovers(title,organization,owner,successor,responsibilities,procedures,contacts,resources,lessons) VALUES(?,?,?,?,?,?,?,?,?)',('Technical club leadership','Campus Robotics Club',owner,successor,'Coordinate club events, maintain project records and assign work.','Hold a weekly meeting and record decisions.','Club faculty coordinator (sample role).','','')).lastrowid
            c.executemany('INSERT INTO tasks(handover_id,title,due,priority,dependency,done) VALUES(?,?,?,?,?,?)',[(hid,'Confirm event venue','', 'High','Faculty approval',0),(hid,'Update equipment inventory','', 'Medium','',0),(hid,'Archive previous meeting notes','', 'Low','',1)])
            c.execute('INSERT INTO audit(handover_id,actor,action) VALUES(?,?,?)',(hid,'Outgoing lead','Created sample handover'))
            c.execute("INSERT INTO meta VALUES('seeded')")
