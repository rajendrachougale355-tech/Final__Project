import os
import psycopg2
from psycopg2.extras import RealDictCursor

DATABASE_URL = os.environ.get("DATABASE_URL")

def get_conn():
    return psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)

def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS menus (
            id SERIAL PRIMARY KEY,
            chef_name VARCHAR(100) NOT NULL,
            locality VARCHAR(100) NOT NULL,
            fssai_no VARCHAR(30) NOT NULL,
            dish_title VARCHAR(150) NOT NULL,
            description TEXT NOT NULL,
            diet_type VARCHAR(20) NOT NULL DEFAULT 'Veg',
            price_inr INTEGER NOT NULL,
            portions_left INTEGER NOT NULL CHECK (portions_left >= 0),
            cutoff_time VARCHAR(20) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS orders (
            id SERIAL PRIMARY KEY,
            menu_id INTEGER REFERENCES menus(id) ON DELETE CASCADE,
            customer_name VARCHAR(100) NOT NULL,
            customer_phone VARCHAR(20) NOT NULL,
            quantity INTEGER NOT NULL CHECK (quantity > 0),
            total_inr INTEGER NOT NULL,
            status VARCHAR(30) NOT NULL DEFAULT 'Confirmed',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # Seed realistic initial kitchens if table is empty
    cur.execute("SELECT COUNT(*) AS cnt FROM menus;")
    if cur.fetchone()["cnt"] == 0:
        cur.execute("""
            INSERT INTO menus (chef_name, locality, fssai_no, dish_title, description, diet_type, price_inr, portions_left, cutoff_time)
            VALUES
            ('Sunita Tai Kitchen', 'Sector 5, Ghansoli', 'FSSAI-215260019821', 'Homestyle Maharashtrian Thali', '4 Soft Phulka, Varan Bhaat, Bharli Vangi, Koshimbir & Pickle', 'Veg', 95, 12, '11:00 AM'),
            ('Meena''s Ghar Ka Khana', 'Sector 8, Ghansoli', 'FSSAI-215260044310', 'Kolhapuri Chicken Thali', '2 Bhakri, Sukka Chicken, Tambda Rassa, Indrayani Rice', 'Non-Veg', 150, 8, '11:30 AM'),
            ('Kavita Didi Tiffins', 'Turbhe Naka', 'FSSAI-215260087112', 'Light Office Dal-Khichdi Box', 'Ghee Moong Dal Khichdi, Roasted Papad, Curd & Mint Chutney', 'Veg', 80, 15, '10:45 AM');
        """)
    conn.commit()
    cur.close()
    conn.close()
