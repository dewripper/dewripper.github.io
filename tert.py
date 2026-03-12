from pathlib import Path

# petanque_store.py
# ระบบร้านขายอุปกรณ์เปตอง (Tkinter + SQLite) – เวอร์ชันอัปเดต (แก้ครบตามคำขอ)
# - พื้นหลังขาว, Login/Register อยู่กลางจอ
# - HomePage: สินค้าแนะนำ + สินค้าลดราคา (เลื่อนดูได้แนวนอน)  ✅
# - เมนู "สินค้าทั้งหมด ⌄" เปลี่ยนเนื้อหาในหน้าเดียว (ไม่เปิดหน้าต่างใหม่)
# - ตะกร้า + การชำระเงิน (QR ตัวอย่าง + อัปโหลดสลิป + ยืนยัน)
# - แอดมิน (dew / 2549)
# - ใช้ราคาหลังหักส่วนลด COALESCE(discount_price, price) ในทุกจุดคำนวณราคา ✅
# - รองรับ JPG/JPEG ผ่าน Pillow ✅
import os
from tkinter import filedialog, messagebox
import os, sqlite3, hashlib, datetime
from tkinter import *
from tkinter import ttk, messagebox, filedialog
from tkinter import simpledialog
import tkinter.font as tkfont
import re
import tkinter as tk
# ✅ เพิ่ม Pillow รองรับ JPG/JPEG
try:
    from PIL import Image, ImageTk
    _PIL_OK = True
except Exception:
    _PIL_OK = False
# ✅ สร้างโฟลเดอร์และรูป fallback ถ้ายังไม่มี
try:
    os.makedirs("images", exist_ok=True)
    _noimg = os.path.join("images", "no_image.png")
    if _PIL_OK and not os.path.exists(_noimg):
        im = Image.new("RGB", (600, 400), (230, 234, 238))
        from PIL import ImageDraw
        d = ImageDraw.Draw(im)
        d.text((20, 20), "NO IMAGE", fill=(90, 90, 90))
        im.save(_noimg)
except Exception:
    pass

LOGO_PATH = "images/logo.png"
SEARCH_ICON_PATH = ''
LOGIN_IMAGE_PATH = "images/logo.png"
REGISTER_IMAGE_PATH = "images/logo.png"
# ================================================
# รูป Hero หลายภาพสำหรับสไลด์
HERO_IMAGES = [
    "images/logo.png"
    "images/logo.png",
    "images/logo.png",
]

DB_PATH = "petanque_store.sqlite3"
QR_IMAGE_PATH = r""   

# ---------- Helper ----------
def sha256(x: str) -> str: return hashlib.sha256(x.encode("utf-8")).hexdigest()
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn
def load_image_or_none(path, subsample=None):
    """โหลดรูปโดยพยายามใช้ Pillow ก่อน (รองรับ JPG/JPEG/PNG) แล้ว fallback เป็น Tk PhotoImage"""
    if not path or not os.path.exists(path): return None
    # ใช้ Pillow ถ้ามี
    if _PIL_OK:
        try:
            img = Image.open(path)
            if subsample and isinstance(subsample, int) and subsample > 1:
                w, h = img.size
                img = img.resize((max(1, w//subsample), max(1, h//subsample)))
            return ImageTk.PhotoImage(img)
        except Exception:
            pass
    # Fallback: Tk PhotoImage (รองรับ PNG/GIF บางเครื่อง)
    try:
        img = PhotoImage(file=path)
        if subsample and isinstance(subsample, int) and subsample > 1:
            img = img.subsample(subsample, subsample)
        return img
    except Exception:
        return None
    
def make_circle_avatar(path, size=120):
    if not _PIL_OK or not path or not os.path.exists(path):
        return None
    try:
        img = Image.open(path).convert("RGBA").resize((size, size), Image.LANCZOS)
        mask = Image.new("L", (size, size), 0)
        from PIL import ImageDraw
        ImageDraw.Draw(mask).ellipse((0,0,size,size), fill=255)
        img.putalpha(mask)
        border = Image.new("RGBA", (size+8, size+8), (0,0,0,0))
        ImageDraw.Draw(border).ellipse((0,0,size+8,size+8), fill=(255,255,255,255))
        border.paste(img, (4,4), img)
        return ImageTk.PhotoImage(border)
    except:
        return None
 
def load_image_fit(path, box_w, box_h):
    """ย่อรูปให้พอดีกล่อง (รักษาอัตราส่วน) แล้วจัดกึ่งกลาง"""
    if not path or not os.path.exists(path):
        return None
    try:
        img = Image.open(path).convert("RGBA")
        img.thumbnail((box_w, box_h), Image.LANCZOS)
        canvas = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
        x = (box_w - img.width) // 2
        y = (box_h - img.height) // 2
        canvas.paste(img, (x, y))
        return ImageTk.PhotoImage(canvas)
    except Exception:
        return None
# ---------- THEME (พื้นหลังขาว + ปุ่มขอบเหลือง) ----------
BG     = "#ffffff"
ACCENT = "#F4CE14"
INPUT_BG = "#ececf1"
TXT_DIM  = "#9ca3af"
CARD_W, CARD_H = 340, 420   # ⬅️ กว้าง×สูง การ์ด
GUTTER = 28                 # ⬅️ ระยะห่างการ์ด

def load_image_cover(path, box_w, box_h):
    """โหลดรูปให้เต็มกรอบแบบ cover (ขยายแล้วครอปส่วนเกิน)"""
    if not path or not os.path.exists(path):
        return None
    try:
        img = Image.open(path).convert("RGBA")
        iw, ih = img.size
        if iw == 0 or ih == 0 or box_w <= 0 or box_h <= 0:
            return None

        scale = max(box_w / iw, box_h / ih)
        new_w, new_h = int(iw * scale), int(ih * scale)
        img = img.resize((new_w, new_h), Image.LANCZOS)

        left   = max(0, (new_w - box_w) // 2)
        top    = max(0, (new_h - box_h) // 2)
        right  = left + box_w
        bottom = top + box_h
        img = img.crop((left, top, right, bottom))

        return ImageTk.PhotoImage(img)
    except Exception:
        return None

def make_placeholder(entry, text):
    entry.insert(0, text); entry.config(fg=TXT_DIM)
    def on_focus_in(e):
        if entry.get() == text:
            entry.delete(0, "end")
            entry.config(fg="#000000", show="*" if "Password" in text else "")
    def on_focus_out(e):
        if entry.get() == "":
            entry.insert(0, text); entry.config(fg=TXT_DIM, show="")
    entry.bind("<FocusIn>", on_focus_in); entry.bind("<FocusOut>", on_focus_out)

class OutlineButton(Canvas):
    def __init__(self, parent, text, command=None, w=180, h=52, r=14,
                 bg=BG, border=ACCENT, fg=ACCENT, hover="#ffe37a"):
        super().__init__(parent, width=w, height=h, highlightthickness=0, bg=bg)
        self._cmd = command; self._border = border; self._hover = hover
        pts = [2+r,2, w-2-r,2, w-2,2, w-2,2+r, w-2,h-2-r, w-2,h-2,
               w-2-r,h-2, 2+r,h-2, 2,h-2, 2,h-2-r, 2,2+r, 2,2]
        self._poly = self.create_polygon(pts, smooth=True, outline=border, width=3, fill=bg)
        self.create_text(w/2, h/2, text=text, fill=fg, font=("Segoe UI", 12, "bold"))

        self.bind("<Button-1>", lambda e: command() if command else None)
        self.bind("<Enter>", lambda e: self.itemconfig(self._poly, outline=hover))
        self.bind("<Leave>", lambda e: self.itemconfig(self._poly, outline=border))


def pill_entry(parent, placeholder="Enter ...", width=28):
    wrap = Frame(parent, bg=BG)
    box  = Frame(wrap, bg=INPUT_BG); box.pack(fill="x")
    e = Entry(box, relief="flat", bg=INPUT_BG, fg="#000000",
              insertbackground="#000000", font=("Segoe UI", 11), width=width)
    e.pack(fill="x", padx=16, pady=12)
    make_placeholder(e, placeholder)
    return wrap, e
def pill_password(parent, placeholder="Enter Password", width=28):
    wrap = Frame(parent, bg=BG)
    box  = Frame(wrap, bg=INPUT_BG); box.pack(fill="x")

    # ช่องรหัส: ใช้สไตล์เดียวกับ pill_entry
    e = Entry(
        box, relief="flat", bg=INPUT_BG, fg="#000000",
        insertbackground="#000000", font=("Segoe UI", 11), width=width
    )
    # เผื่อที่ไว้ให้ปุ่มตาทางขวา (padding ขวาเยอะขึ้น)
    e.pack(fill="x", padx=(16, 46), pady=12)

    # ใช้ placeholder เดิม — จะตั้ง show="*" อัตโนมัติเมื่อโฟกัส (ถ้าเป็น Password)
    make_placeholder(e, placeholder)

    # ปุ่มตา toggle
    visible = {"on": False}
    def toggle():
        # ถ้าปัจจุบันซ่อน => เปิด, ถ้าเปิด => ซ่อน
        if e.cget("show") == "*":
            e.config(show="")      # โชว์
            btn.config(text="🙈")
        else:
            e.config(show="*")     # ซ่อน
            btn.config(text="👁")

    btn = Button(
        box, text="👁", relief="flat",
        bg=INPUT_BG, fg="#111111",
        activebackground=INPUT_BG, cursor="hand2",
        command=toggle
    )
    # วางชิดขวาบนกรอบเดียวกับช่องกรอก
    btn.place(relx=1.0, x=-12, rely=0.5, anchor="e")

    return wrap, e

def make_scrollable(parent):
    wrap = Frame(parent, bg=BG)
    canvas = Canvas(wrap, bg=BG, highlightthickness=0)
    vbar = ttk.Scrollbar(wrap, orient="vertical", command=canvas.yview)
    inner = Frame(canvas, bg=BG)

    # อัปเดต scrollregion ตามเนื้อหา
    inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

    # ★ ทำให้ inner กว้างเท่ากับ canvas เสมอ (เพื่อให้วางการ์ดได้หลายคอลัมน์)
    win_id = canvas.create_window((0, 0), window=inner, anchor="nw")
    def _resize_inner(e):
        canvas.itemconfig(win_id, width=e.width)
    canvas.bind("<Configure>", _resize_inner)

    canvas.configure(yscrollcommand=vbar.set)
    canvas.pack(side="left", fill="both", expand=True)
    vbar.pack(side="right", fill="y")
    return wrap, inner

def price_widgets(parent, price, discount):
    if discount and discount < price:
        f = tkfont.Font(parent, family="Segoe UI", size=10)
        f.configure(overstrike=True)
        Label(parent, text=f"{price:,.2f} บาท", bg=BG, fg="#888", font=f).pack(anchor="w")
        Label(parent, text=f"{discount:,.2f} บาท", bg=BG, fg="#d02", font=("Segoe UI", 12, "bold")).pack(anchor="w")
    else:
        Label(parent, text=f"{price:,.2f} บาท", bg=BG).pack(anchor="w")


# --- NEW: ปุ่มตัวเลือกแบบกลุ่ม (น้ำหนัก/ขนาด) ---
def make_choice_group(parent, title, options, var: StringVar):
    wrap = Frame(parent, bg=BG)
    Label(wrap, text=title, bg=BG, fg="#666").pack(anchor="w")
    bar = Frame(wrap, bg=BG); bar.pack(anchor="w", pady=(2,0))

    btns = []
    def select(val):
        var.set(val)
        for b in btns:
            if b['text'] == val:
                b.config(bg="#111111", fg="#ffffff")
            else:
                b.config(bg="#e5e7eb", fg="#111111")

    for opt in options:
        b = Button(bar, text=opt, relief="flat", bg="#e5e7eb", fg="#111111",
                   activebackground="#d1d5db", padx=10, pady=6,
                   command=lambda v=opt: select(v))
        b.pack(side="left", padx=4, pady=4)
        btns.append(b)
    return wrap

# --- NEW: หาไฟล์รูปเพิ่มเติมตามแพทเทิร์น ---
def find_extra_images(main_path):
    """
    คืนลิสต์รูปเพิ่มเติม base_1..base_4 อย่างมาก 4 รูป
    ต่อหนึ่งตำแหน่ง (1..4) เลือกไฟล์แรกที่พบ แล้วหยุดทันที (กันซ้ำ .png/.jpg/.jpeg)
    """
    out = []
    if not main_path:
        return out
    base, ext = os.path.splitext(main_path)

    # ลำดับสกุลที่ให้ลอง
    cand_exts = [ext, ".png", ".jpg", ".jpeg", ".webp", ".jfif"]
    seen = set()

    for i in range(1, 5):  # จำกัด 4 ช่อง
        picked = None
        for ex in cand_exts:
            p = f"{base}_{i}{ex}"
            if os.path.exists(p):
                picked = p
                break
        if picked and picked not in seen:
            out.append(picked)
            seen.add(picked)
    return out

# ---------- DB init ----------
def ensure_image_path_column(cur):
    cur.execute("PRAGMA table_info(products)")
    cols = [r[1] for r in cur.fetchall()]
    if "image_path" not in cols:
        cur.execute("ALTER TABLE products ADD COLUMN image_path TEXT")

def ensure_featured_column(cur):
    cur.execute("PRAGMA table_info(products)")
    cols = [r[1] for r in cur.fetchall()]
    if "is_featured" not in cols:
        cur.execute("ALTER TABLE products ADD COLUMN is_featured INTEGER NOT NULL DEFAULT 0")

def ensure_discount_column(cur):
    cur.execute("PRAGMA table_info(products)")
    cols = [r[1] for r in cur.fetchall()]
    if "discount_price" not in cols:
        cur.execute("ALTER TABLE products ADD COLUMN discount_price REAL")

def ensure_cart_note_index(cur):
    # กันกรณีฐานเก่าที่ยังไม่มี note
    cur.execute("PRAGMA table_info(carts)")
    cols = [r[1] for r in cur.fetchall()]
    if "note" not in cols:
        try:
            cur.execute("ALTER TABLE carts ADD COLUMN note TEXT")
        except Exception:
            pass
    cur.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS carts_unique
        ON carts(user_id, product_id, COALESCE(note, ''))
    """)
    
def ensure_user_extra_columns(cur):
    cur.execute("PRAGMA table_info(users)")
    cols = [r[1] for r in cur.fetchall()]

    # เพิ่มคอลัมน์ email
    if "email" not in cols:
        cur.execute("ALTER TABLE users ADD COLUMN email TEXT")

    # เพิ่มคอลัมน์ phone
    if "phone" not in cols:
        cur.execute("ALTER TABLE users ADD COLUMN phone TEXT")

    # เพิ่มคอลัมน์ profile_img
    if "profile_img" not in cols:
        cur.execute("ALTER TABLE users ADD COLUMN profile_img TEXT")

def ensure_last_reset_column(cur):
    cur.execute("PRAGMA table_info(users)")
    cols = [r[1] for r in cur.fetchall()]
    if "last_password_reset_at" not in cols:
        cur.execute("ALTER TABLE users ADD COLUMN last_password_reset_at TEXT")

def init_db():
    conn = get_conn(); c = conn.cursor()
    # users
    c.execute("""CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'user',
        full_name TEXT
    )""")
    ensure_user_extra_columns(c)
    ensure_last_reset_column(c)
  
    # products
    c.execute("""CREATE TABLE IF NOT EXISTS products(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        brand TEXT,
        category TEXT,
        price REAL NOT NULL,
        stock INTEGER NOT NULL DEFAULT 0,
        description TEXT,
        is_deleted INTEGER NOT NULL DEFAULT 0
    )""")
    ensure_image_path_column(c)
    ensure_discount_column(c)
    ensure_featured_column(c)   # << เพิ่มบรรทัดนี้


    # carts
    c.execute("""CREATE TABLE IF NOT EXISTS carts(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        qty INTEGER NOT NULL,
        note TEXT,
        UNIQUE(user_id, product_id, note),
        FOREIGN KEY(user_id) REFERENCES users(id),
        FOREIGN KEY(product_id) REFERENCES products(id)
    )""")
    ensure_cart_note_index(c)

    c.execute("""
        CREATE TABLE IF NOT EXISTS orders(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            subtotal REAL DEFAULT 0,
            vat REAL DEFAULT 0,
            total REAL DEFAULT 0,
            status TEXT DEFAULT 'pending',
            created_at TEXT,
            payment_ref TEXT
        )
        """)
    try:
        c.execute("ALTER TABLE orders ADD COLUMN vat REAL DEFAULT 0")
    except: 
        pass

    try:
        c.execute("ALTER TABLE orders ADD COLUMN grand_total REAL DEFAULT 0")
    except:
        pass
    c.execute("""CREATE TABLE IF NOT EXISTS order_items(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        qty INTEGER NOT NULL,
        price REAL NOT NULL
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS payments(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        slip_path TEXT,
        verify_status TEXT NOT NULL DEFAULT 'pending',
        uploaded_at TEXT NOT NULL
    )""")
    c.execute("""
    CREATE UNIQUE INDEX IF NOT EXISTS idx_payments_order_id
    ON payments(order_id)
    """)
    c.execute("""CREATE TABLE IF NOT EXISTS receipts(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        receipt_no TEXT NOT NULL UNIQUE,
        issued_at TEXT NOT NULL,
        total REAL NOT NULL,
        url TEXT
    )""")

    # seed admin
    c.execute("SELECT id FROM users WHERE username='dew'")
    if not c.fetchone():
        c.execute("INSERT INTO users(username,password_hash,role,full_name) VALUES(?,?,?,?)",
                  ('dew', sha256('2549'), 'admin', 'Dew Admin'))

    # seed products 
    c.execute("SELECT COUNT(*) FROM products")
    if c.fetchone()[0] == 0:
        sample = [
    # ลูกเปตอง
                ('Obut 74/700g', 'Obut', 'ลูกเปตอง', 1990, 15, 'สแตนเลส แข่งขัน', 1790, ''),
                ('Marathon M1 73/690g', 'Marathon', 'ลูกเปตอง', 1590, 20, 'นิยมในไทย', None, ''),
                ('GRAND SPORT G-700', 'GRAND SPORT', 'ลูกเปตอง', 1390, 18, 'ทนทาน', 1190, ''),
                ('La Franc L74', 'La Franc', 'ลูกเปตอง', 2150, 12, 'บาลานซ์ดี', None, ''),
                ('Obut RCX 76/690g', 'Obut', 'ลูกเปตอง', 2490, 10, 'ท็อปรุ่นแข่งขัน', 2290, ''),

    # ลูกแก่น
                ('ลูกแก่น สีส้ม', None, 'ลูกแก่น', 60, 100, 'ไม้เนื้อแข็ง', None, ''),
                ('ลูกแก่น สีเขียว', None, 'ลูกแก่น', 60, 80, 'ไม้เนื้อแข็ง', None, ''),
                ('ลูกแก่น พลาสติกฟ้า', None, 'ลูกแก่น', 40, 120, 'ทนทาน ราคาถูก', 30, ''),   # ✅ ลดราคา

    # อุปกรณ์วัดระยะ
                ('สายวัดระยะ 2m', None, 'อุปกรณ์วัดระยะ', 150, 30, 'ใช้ตัดสินลูกใกล้เป้า', None, ''),
                ('สายวัดระยะ 5m', None, 'อุปกรณ์วัดระยะ', 250, 20, 'ใช้ในสนามแข่ง', 220, ''), # ✅ ลดราคา
                ('เวอร์เนียร์วัดลูก', None, 'อุปกรณ์วัดระยะ', 350, 15, 'วัดละเอียดระดับ mm', None, ''),

    # อุปกรณ์เสริม
                ('วงกลมโยนพับได้', None, 'อุปกรณ์เสริมอื่นๆ', 220, 25, 'พกง่าย น้ำหนักเบา', None, ''),
                ('กระเป๋าใส่ลูกเปตอง', None, 'อุปกรณ์เสริมอื่นๆ', 320, 40, 'ใส่ได้ 3 ลูก', 280, ''), # ✅ ลดราคา
                ('ถุงมือกันลื่น', None, 'อุปกรณ์เสริมอื่นๆ', 180, 35, 'ผ้ายืด เกาะมือดี', None, ''),
                ('ผ้าเช็ดลูกไมโครไฟเบอร์', None, 'อุปกรณ์เสริมอื่นๆ', 90, 50, 'เช็ดทำความสะอาด', None, '')
        ]


        c.executemany("""INSERT INTO products(name,brand,category,price,stock,description,discount_price,image_path)
                         VALUES(?,?,?,?,?,?,?,?)""", sample)

    conn.commit(); conn.close()

# ---------- Pages ----------
class HomePage(Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        self._hero_imgs = []
        self._hero_idx = 0
        self._hero_label = None
        self._hero_wrap = None
        self._hero_after = None

    def _card(self, parent, app, row, col, product):
        (pid, name, brand, cat, price, stock, desc, img_path, discount) = product
        if not img_path or not os.path.exists(img_path):
            img_path = os.path.join("images", "no_image.png")

        # ✅ ไม่มีกรอบ ไม่มีเส้น ไม่มี bd
        card = Frame(parent, bg=BG, width=CARD_W, height=CARD_H)
        card.grid(row=row, column=col, sticky="n", padx=14, pady=20)
        card.grid_propagate(False)

        # ✅ รูปเต็ม card + ไม่มีสีพื้นหลังเทา
        IMG_W, IMG_H = 320, 240     # ⬅️ รูปใหญ่ขึ้นตามขนาดการ์ดใหม่
        pimg = load_image_cover(img_path, IMG_W, IMG_H)

        if pimg:
            L = Label(card, image=pimg, bg=BG)
            L.image = pimg
            L.pack(fill="x")
        else:
            Label(card, text="[รูปสินค้า]", bg=BG, fg="#666",
                width=IMG_W, height=8).pack()

        # ✅ Block ข้อความด้านล่าง — สไตล์ Nike
        info = Frame(card, bg=BG)
        info.pack(fill="x", padx=4, pady=6)

        Label(info, text=name, bg=BG, fg="#111111",
            font=("Segoe UI", 13, "bold"), anchor="w", justify="left")\
            .pack(anchor="w")

        Label(info, text=f"{desc[:40]}...", bg=BG, fg="#666666",
            font=("Segoe UI", 10), anchor="w", justify="left")\
            .pack(anchor="w", pady=(2, 0))

        # ✅ ราคาแบบ Nike + ขีดฆ่าถ้ามีลดราคา
        if discount and discount < price:
            f = tkfont.Font(card, family="Segoe UI", size=11)
            f.configure(overstrike=True)

            Label(info, text=f"฿{price:,.0f}", bg=BG, fg="#888",
                font=f).pack(anchor="w")

            Label(info, text=f"฿{discount:,.0f}", bg=BG, fg="#111",
                font=("Segoe UI", 15, "bold")).pack(anchor="w", pady=(0, 2))

        else:
            Label(info, text=f"฿{price:,.0f}", bg=BG, fg="#111",
                font=("Segoe UI", 15, "bold")).pack(anchor="w")
        
        # ✅ คลิกการ์ดเข้า Product Detail ได้ทุกจุด
        def open_detail(_evt=None):
            app.show_product_detail(pid)

        def bind_all_click(w):
            w.bind("<Button-1>", open_detail)
            try:
                w.configure(cursor="hand2")
            except Exception:
                pass
            for ch in getattr(w, "winfo_children", lambda: [])():
                bind_all_click(ch)

        bind_all_click(card)
        # ย้ำให้ตัวการ์ดคลิกได้แน่ๆ
        card.bind("<Button-1>", open_detail)
        try:
            card.configure(cursor="hand2")
        except Exception:
            pass

    def _relayout_cards(self, container, rows):
        """คำนวณจำนวนคอลัมน์จากความกว้างจริง แล้ววางการ์ดขนาดคงที่"""
        container.update_idletasks()  # ให้ได้ความกว้างจริงก่อน
        w = max(container.winfo_width(), container.winfo_reqwidth(), 1)

        # เวลาคำนวณให้รวมช่องว่าง (GUTTER) เข้ามาด้วย
        cols = max(1, (w + GUTTER) // (CARD_W + GUTTER))

        # ถ้าไม่เปลี่ยนอะไร ไม่ต้องจัดใหม่
        if getattr(container, "_cols", None) == cols and getattr(container, "_count", None) == len(rows):
            return
        container._cols = cols
        container._count = len(rows)

        # รีเซ็ต layout เดิม
        for ch in container.winfo_children():
            ch.destroy()
        # ปิดการยืดของทุกคอลัมน์
                # ปิดการยืดของทุกคอลัมน์
                # ปิดการยืดของทุกคอลัมน์
        for i in range(0, max(cols, 1) + 5):
            container.grid_columnconfigure(i, weight=0)

        # วางการ์ด
        for i, prod in enumerate(rows):
            r, c = divmod(i, cols)
            self._card(container, self.app, r, c, prod)

    def render(self):
        for w in self.winfo_children():
            w.destroy()

        # scrollable frame
        wrap, inner = make_scrollable(self)
        wrap.pack(fill="both", expand=True)

        # ================= HERO =================
        self._hero_wrap = Frame(inner, bg=BG)
        self._hero_wrap.pack(fill="x", padx=0, pady=(0, 0))

        self._hero_box = Frame(self._hero_wrap, bg="#111111", height=420)
        self._hero_box.pack(fill="x")
        self._hero_box.pack_propagate(False)

        def _auto_hero_height(event=None):
            if getattr(self, "_hero_sz_after", None):
                try:
                    self.after_cancel(self._hero_sz_after)
                except:
                    pass

            def _apply():
                w = max(1, self._hero_wrap.winfo_width())
                h = int(w * 0.35)
                self._hero_box.config(height=h)

            self._hero_sz_after = self.after(60, _apply)

        self._hero_wrap.bind("<Configure>", _auto_hero_height)
        _auto_hero_height()

        self._hero_label = Label(self._hero_box, bg="#111111")
        self._hero_label.place(relx=0.5, rely=0.5, anchor="center")

        self._hero_box.bind("<Configure>", lambda e: self._hero_render())

        btn_left = Button(
            self._hero_box, text="‹",
            font=("Segoe UI", 24, "bold"),
            bg="#111111", fg="#ffffff",
            activebackground="#111111",
            relief="flat", bd=0,
            command=lambda: self._hero_go(-1)
        )
        btn_left.place(relx=0.02, rely=0.5, anchor="w")

        btn_right = Button(
            self._hero_box, text="›",
            font=("Segoe UI", 24, "bold"),
            bg="#111111", fg="#ffffff",
            activebackground="#111111",
            relief="flat", bd=0,
            command=lambda: self._hero_go(1)
        )
        btn_right.place(relx=0.98, rely=0.5, anchor="e")

        self._hero_dots = Frame(self._hero_wrap, bg=BG)
        self._hero_dots.pack(pady=(6, 8))

        self._hero_render()

        # autoplay
        if getattr(self, "_hero_after", None):
            try:
                self.after_cancel(self._hero_after)
            except:
                pass

        self._hero_after = self.after(4000, self._hero_autoplay)

        # ================= สินค้าแนะนำ =================

        Label(
            inner,
            text="สินค้าแนะนำ",
            font=("Segoe UI", 18, "bold"),
            bg=BG
        ).pack(anchor="w", padx=14, pady=(12, 0))

        grid_featured = Frame(inner, bg=BG)
        grid_featured.pack(fill="x", padx=14, pady=10)

        rows = self.app.db("""
            SELECT id,name,IFNULL(brand,''),IFNULL(category,''),price,stock,
                IFNULL(description,''),IFNULL(image_path,''),discount_price
            FROM products
            WHERE IFNULL(is_deleted,0)=0
            AND IFNULL(is_featured,0)=1
            ORDER BY id DESC
            LIMIT 6
        """, all=True)

        # fallback ถ้าไม่มีสินค้าแนะนำ
        if not rows:
            rows = self.app.db("""
                SELECT id,name,IFNULL(brand,''),IFNULL(category,''),price,stock,
                    IFNULL(description,''),IFNULL(image_path,''),discount_price
                FROM products
                WHERE IFNULL(is_deleted,0)=0
                ORDER BY id DESC
                LIMIT 6
            """, all=True)

        COLS = 3

        for i in range(COLS):
            grid_featured.grid_columnconfigure(i, weight=1)

        for i, prod in enumerate(rows):
            r, c = divmod(i, COLS)
            self._card(grid_featured, self.app, r, c, prod)

        # ================= สินค้าลดราคา =================

        Label(
            inner,
            text="สินค้าลดราคา",
            font=("Segoe UI", 18, "bold"),
            bg=BG
        ).pack(anchor="w", padx=14, pady=(12, 0))

        grid_disc = Frame(inner, bg=BG)
        grid_disc.pack(fill="x", padx=14, pady=10)

        disc_rows = self.app.db("""
            SELECT id,name,IFNULL(brand,''),IFNULL(category,''),price,stock,
                IFNULL(description,''),IFNULL(image_path,''),discount_price
            FROM products
            WHERE IFNULL(is_deleted,0)=0
            AND discount_price IS NOT NULL
            AND discount_price < price
            ORDER BY id DESC
            LIMIT 6
        """, all=True)

        if not disc_rows:
            Label(
                grid_disc,
                text="ขณะนี้ยังไม่มีสินค้าลดราคา",
                bg=BG,
                fg="#666"
            ).grid(row=0, column=0, padx=8, pady=8)

        else:
            COLS = 3

            for i in range(COLS):
                grid_disc.grid_columnconfigure(i, weight=1)

            for i, prod in enumerate(disc_rows):
                r, c = divmod(i, COLS)
                self._card(grid_disc, self.app, r, c, prod)

    def _hero_valid_paths(self):
        return [p for p in HERO_IMAGES if p and os.path.exists(p)]

    def _hero_render(self):
        paths = self._hero_valid_paths()
        if not paths:
            self._hero_label.config(text=".", fg="#cccccc", bg="#111111")
            return
        if not hasattr(self, "_hero_box") or not self._hero_box.winfo_exists():
            return

        box_w = max(1, self._hero_box.winfo_width())
        box_h = max(1, self._hero_box.winfo_height())

        img = load_image_cover(paths[self._hero_idx % len(paths)], box_w, box_h)

        if img:
            self._hero_label.config(image=img, text="")
            self._hero_label.image = img
        for w in self._hero_dots.winfo_children():
            w.destroy()
        for i in range(len(paths)):
            Label(self._hero_dots,
                text="●" if i == (self._hero_idx % len(paths)) else "○",
                bg=BG,
                fg="#ffffff" if i == (self._hero_idx % len(paths)) else "#9ca3af",
                font=("Segoe UI", 10, "bold")).pack(side="left", padx=3)

    def _hero_go(self, step):
        paths = self._hero_valid_paths()
        if not paths:
            return
        self._hero_idx = (self._hero_idx + step) % len(paths)
        self._hero_render()
        if getattr(self, "_hero_after", None):
            try:
                self.after_cancel(self._hero_after)
            except Exception:
                pass
            self._hero_after = None
        if self.winfo_exists():
            self._hero_after = self.after(4000, self._hero_autoplay)

    def _hero_autoplay(self):
        paths = self._hero_valid_paths()
        if not paths:
            return
        self._hero_idx = (self._hero_idx + 1) % len(paths)
        self._hero_render()
        if getattr(self, "_hero_after", None):
            try:
                self.after_cancel(self._hero_after)
            except Exception:
                pass
            self._hero_after = None
        if self.winfo_exists():
            self._hero_after = self.after(4000, self._hero_autoplay)

    def pack(self, *a, **kw):
        super().pack(*a, **kw)
        self.render()
class ProductCardsPage(Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        self.current_filter = {}

    def pack(self, *a, **kw):
        super().pack(*a, **kw)
        self.render(
            category=self.current_filter.get("category"),
            brand=self.current_filter.get("brand"),
            q=self.current_filter.get("q")
        )

    def render(self, category=None, brand=None, q=None):
        for w in self.winfo_children():
            w.destroy()

        # --- เงื่อนไขดึงสินค้า ---
        where = ["is_deleted=0"]; params = []
        if category: where.append("category=?"); params.append(category)
        if brand:    where.append("brand=?");    params.append(brand)
        if q and q.strip():
            where.append("(name LIKE ? OR description LIKE ? OR brand LIKE ? OR category LIKE ?)")
            params += [f"%{q}%", f"%{q}%", f"%{q}%", f"%{q}%"]

        sql = """SELECT id,name,IFNULL(brand,''),IFNULL(category,''),price,stock,
                        IFNULL(description,''),IFNULL(image_path,''),discount_price
                 FROM products"""
        if where: sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY id DESC"
        rows = self.app.db(sql, tuple(params), all=True)

        # --- พื้นที่เลื่อน + กริด 3 คอลัมน์ ---
        wrap, inner = make_scrollable(self)
        wrap.pack(fill="both", expand=True, padx=14, pady=10)

        grid = Frame(inner, bg=BG)
        grid.pack(fill="x")

        COLS = 3
        for i in range(COLS):
            grid.grid_columnconfigure(i, weight=1)

        if not rows:
            Label(grid, text="ไม่พบสินค้า", bg=BG, fg="#666")\
                .grid(row=0, column=0, padx=8, pady=8)
            return

        for i, prod in enumerate(rows):
            r, c = divmod(i, COLS)
            self.app.page_home._card(grid, self.app, r, c, prod)
    

    def pack(self, *a, **kw):
        super().pack(*a, **kw)
        self.render(
            category=self.current_filter.get("category"),
            brand=self.current_filter.get("brand"),
            q=self.current_filter.get("q")
        )

class ProductDetailPage(Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        self.product = None
        self._gallery_imgs = []   # เก็บอ้างอิงรูปกัน GC
        self._main_img_obj = None
        self._thumb_wrap = None
        self._main_img_label = None

    def _set_main_image(self, path):
        # โหลดภาพหลัก (ลดขนาดด้วย subsample=2 ถ้ารูปใหญ่)
        img = load_image_or_none(path, subsample=2) if path else None
        if img:
            self._main_img_label.config(image=img, text="")
            self._main_img_label.image = img
            self._main_img_obj = img
        else:
            self._main_img_label.config(image="", text="[ไม่มีรูป]", width=40, height=20)

    def load_product(self, product):
        self.product = product
        for w in self.winfo_children():
            w.destroy()

        (pid, name, brand, cat, price, stock, desc, img_path, discount) = product

        # ===== พื้นที่บน: แบ่ง 2 คอลัมน์เท่าๆ กัน =====
        top = Frame(self, bg=BG)
        top.pack(fill="both", expand=True, padx=20, pady=10)

        # คอลัมน์ซ้าย/ขวาเท่ากัน และยืดเต็มพื้นที่
        top.grid_columnconfigure(0, weight=1, uniform="col")
        top.grid_columnconfigure(1, weight=1, uniform="col")
        top.grid_rowconfigure(0, weight=1)   # ช่วยให้จัดกลางแนวตั้งง่ายขึ้น

        # ================= ซ้าย: รูปหลัก + แกลเลอรี =================
        left = Frame(top, bg=BG)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 20))
        # ทำ 3 แถว: เว้นบน/ล่าง (weight=1) เพื่อดันคอนเทนต์แถวกลางให้ "อยู่กึ่งกลางแนวตั้ง"
        left.grid_rowconfigure(0, weight=1)
        left.grid_rowconfigure(1, weight=0)
        left.grid_rowconfigure(2, weight=1)
        left.grid_columnconfigure(0, weight=1)

        # กล่องกลางสำหรับรูปและแกลเลอรี (อยู่แถวกลาง)
        left_mid = Frame(left, bg=BG)
        # สร้าง label หลักครั้งเดียว
        if not hasattr(self, "_main_img_label") or self._main_img_label is None or not self._main_img_label.winfo_exists():
            self._main_img_label = Label(left_mid, bg=BG, bd=0, highlightthickness=0)
            self._main_img_label.pack(pady=(0, 10))

        left_mid.grid(row=1, column=0, sticky="n", pady=0)

        # รูปหลัก — ใช้ subsample=2 ถ้ารูปใหญ่มาก; ถ้าต้องการใหญ่ขึ้น ลองตัด subsample ออก
        MAIN_W, MAIN_H = 520, 360
        if not img_path or not os.path.exists(img_path):
            img_path = os.path.join("images", "no_image.png")

        main_img = load_image_cover(img_path, MAIN_W, MAIN_H)
        if main_img:
            self._main_img_label.config(image=main_img, text="")
            self._main_img_label.image = main_img
        else:
            self._main_img_label.config(image="", text="[ไม่มีรูป]", width=40, height=20)

        # ===== แกลเลอรีรูปเพิ่มเติม (4 ช่องคงที่ ขนาดเท่ากัน) =====
        self._gallery_imgs = []  # กัน GC
        thumbs_wrap = Frame(left_mid, bg=BG)
        thumbs_wrap.pack(anchor="center", pady=(2, 0))

        # เตรียม paths 4 ช่อง (ไม่พอให้เป็น None)
        thumb_paths = find_extra_images(img_path) if 'find_extra_images' in globals() else []
        while len(thumb_paths) < 4:
            thumb_paths.append(None)
        thumb_paths = thumb_paths[:4]

        TH_W, TH_H = 96, 96  # ขนาดรูปย่อให้เท่ากัน

        def _swap_main(path):
            if not path:
                return
            im = load_image_cover(path, MAIN_W, MAIN_H)
            if im:
                self._main_img_label.config(image=im, text="")
                self._main_img_label.image = im

        for i, p in enumerate(thumb_paths, start=1):
            cell = Frame(thumbs_wrap, bg=BG, width=TH_W, height=TH_H)
            cell.pack_propagate(False)
            cell.pack(side="left", padx=6, pady=6)

            if p and os.path.exists(p):
                timg = load_image_cover(p, TH_W, TH_H) or load_image_or_none(p)
                if timg:
                    self._gallery_imgs.append(timg)
                    L = Label(cell, image=timg, bg="#f3f4f6", bd=0, highlightthickness=0, cursor="hand2")
                    L.image = timg
                    L.pack(fill="both", expand=True)
                    L.bind("<Button-1>", lambda e, path=p: _swap_main(path))
                    continue  # ไปช่องถัดไป

            # ถ้าไม่มีรูปของช่องนี้ → ทำ placeholder ขนาดเท่ากัน
            ph = Frame(cell, bg="#e5e7eb")
            ph.pack(fill="both", expand=True)
            Label(ph, text=f"{i}", bg="#e5e7eb", fg="#6b7280").pack(expand=True)


        # ================= ขวา: รายละเอียดสินค้า =================
        right = Frame(top, bg=BG)
        right.grid(row=0, column=1, sticky="nsew", padx=(20, 0))
        # จัดกึ่งกลางแนวตั้งแบบเดียวกับฝั่งซ้าย: 3 แถว
        right.grid_rowconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=0)
        right.grid_rowconfigure(2, weight=1)
        right.grid_columnconfigure(0, weight=1)

        # กล่องเนื้อหากลาง (ให้มันลอยอยู่กลางแนวตั้งของฝั่งขวา)
        info = Frame(right, bg=BG)
        info.grid(row=1, column=0, sticky="n", padx=0)

        Label(
            info, text=name,
            bg=BG, fg="#000",
            font=("Segoe UI", 28, "bold"),
            wraplength=500,       # ✅ ป้องกันล้น
            justify="left"
        ).pack(anchor="w")

        Label(
            info, text=f"ยี่ห้อ : {brand or '-'}",
            bg=BG, fg="#666",
            font=("Segoe UI", 14),
            wraplength=500,       # ✅ เพิ่มด้วย
            justify="left"
        ).pack(anchor="w", pady=(10, 0))

        price_widgets(info, price, discount)

        # ✅ แสดงจำนวนคงเหลือจริงจากฐานข้อมูล
        row_stock = self.app.db(
            "SELECT stock FROM products WHERE id=?",
            (pid,),
            one=True
        )
        if row_stock is not None:
            stock_now = row_stock[0]
            Label(
                info,
                text=f"คลัง: {stock_now} ชิ้น",
                bg=BG,
                fg="#666666",
                font=("Segoe UI", 12)
            ).pack(anchor="w", pady=(4, 0))
        else:
            Label(
                info,
                text="คลัง: ไม่ทราบจำนวน",
                bg=BG,
                fg="#666666",
                font=("Segoe UI", 12)
            ).pack(anchor="w", pady=(4, 0))

        # ตัวเลือก (น้ำหนัก/ขนาด) – ใช้ปุ่มกดแบบไฮไลต์ (ถ้ามี helper make_choice_group)
        note_var = StringVar(value="")
        weight_var = StringVar(value="")
        size_var = StringVar(value="")
        color_var = StringVar(value="")
        if cat == "ลูกเปตอง" and 'make_choice_group' in globals():
            g1 = make_choice_group(info, "น้ำหนัก (g)", ["660", "670", "680", "690", "700"], weight_var)
            g1.pack(anchor="w", pady=(10, 0))
            g2 = make_choice_group(info, "ขนาด (mm)", ["71", "72", "73", "74"], size_var)
            g2.pack(anchor="w", pady=(6, 0))

            def build_note(*_):
                note_var.set(f"น้ำหนัก:{weight_var.get()} ขนาด:{size_var.get()}")
            weight_var.trace_add("write", build_note)
            size_var.trace_add("write", build_note)

        elif cat == "ลูกแก่น" and 'make_choice_group' in globals():
            gcolor = make_choice_group(info, "สีลูกแก่น",
                               ["เหลือง", "ส้ม", "แดง", "ฟ้า", "เขียว", "ขาว"],
                               color_var)

            gcolor.pack(anchor="w", pady=(10, 0))

            def build_note_core(*_):
                note_var.set(f"สี:{color_var.get()}")
            color_var.trace_add("write", build_note_core)

        # --- ปุ่ม + จำนวน (ชิดซ้ายตลอด) ---
        act = Frame(info, bg=BG)
        act.pack(fill="x", pady=14)

        # ใช้ grid แล้วล็อกซ้าย: col2 เป็นตัวดันพื้นที่ไปทางขวา
        act.grid_columnconfigure(0, weight=0)   # ปุ่ม
        act.grid_columnconfigure(1, weight=0)   # จำนวน
        act.grid_columnconfigure(2, weight=1)   # ช่องว่างขวา (ดันทุกอย่างไปซ้าย)

        def add():
            if not self.app.require_login():
                return

            # ✅ มีตัวเลือกให้เลือก ? → ต้องเลือก
            if cat in ("ลูกเปตอง", "ลูกแก่น"):
                note = note_var.get().strip()
                if not note:
                    messagebox.showwarning(
                        "กรุณาเลือกตัวเลือก",
                        "กรุณาเลือกตัวเลือกของสินค้าให้ครบถ้วนก่อนสั่งซื้อ"
                    )
                    return
            else:
                # ✅ ไม่มีตัวเลือกก็ให้ note เป็น None ได้
                note = None

            uid = self.app.current_user["id"]
            qv = 1

            self.app.db("""
            INSERT INTO carts(user_id, product_id, qty, note)
            VALUES(?,?,?,?)
            ON CONFLICT(user_id, product_id, note)
            DO UPDATE SET qty = qty + excluded.qty
            """, (uid, pid, qv, note), commit=True)
            self.app.refresh_cart_badge()
            messagebox.showinfo("ตะกร้า", f"เพิ่ม {name} x {qv} แล้ว")

        btn_add = Button(
            act, text="เพิ่มในตะกร้า",
            bg="#000", fg="white",
            activebackground="#333", activeforeground="white",
            font=("Segoe UI", 20, "bold"),
            relief="flat", padx=20, pady=10,
            command=add
        )
        btn_add.grid(row=0, column=0, sticky="w")   # ⬅️ ล็อกชิดซ้าย

        # ตัวดันพื้นที่ขวา ให้ทุกอย่างคงชิดซ้ายเสมอ
        Frame(act, bg=BG).grid(row=0, column=2, sticky="we")
                # ===== รายละเอียดสินค้า (เฉพาะข้อความ) =====
        sep = ttk.Separator(self, orient="horizontal")
        sep.pack(fill="x", padx=40, pady=(10, 8))

        detail_wrap = Frame(self, bg=BG)
        detail_wrap.pack(fill="x", padx=40, pady=(0, 60))

        Label(
            detail_wrap, text="รายละเอียดสินค้า",
            bg=BG, fg="#111111", font=("Segoe UI", 16, "bold")
        ).pack(anchor="w", pady=(0, 6))

        desc_txt = (desc or "").strip() or "—"
        Label(
            detail_wrap, text=desc_txt,
            bg=BG, fg="#111111", font=("Segoe UI", 12),
            wraplength=900, justify="left"
        ).pack(anchor="w")

class LoginSplitPage(Frame):
    def __init__(self, parent, app, side_image_path=None):
        super().__init__(parent, bg=BG)
        self.app = app

       # --- โครงสองคอลัมน์: ซ้าย=ภาพ, ขวา=ฟอร์ม (ครึ่ง/ครึ่ง) ---
        wrapper = Frame(self, bg=BG)
        wrapper.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)

        # ให้หน้าและ wrapper ยืดเต็ม
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ซ้าย/ขวา ครึ่งต่อครึ่งจริง
        wrapper.grid_columnconfigure(0, weight=1, uniform="half")
        wrapper.grid_columnconfigure(1, weight=1, uniform="half")
        wrapper.grid_rowconfigure(0, weight=1)

        # ===== ซ้าย: ภาพเต็มครึ่งซ้าย =====
        left = Frame(wrapper, bg="#0f0f0f")
        left.grid(row=0, column=0, sticky="nsew")

        # ป้ายภาพที่ยืดตามกรอบจริง
        self._left_login_img = Label(left, bg="#0f0f0f", bd=0, highlightthickness=0)
        self._left_login_img.pack(fill="both", expand=True)

        def _render_left_login_img(event=None, path=side_image_path):
            w = max(1, left.winfo_width())
            h = max(1, left.winfo_height())
            im = load_image_cover(path, w, h) if path else None
            if im:
                self._left_login_img.config(image=im, text="")
                self._left_login_img.image = im
            else:
                self._left_login_img.config(image="", text=".", fg="#bbb")

        left.bind("<Configure>", _render_left_login_img)
        _render_left_login_img()
        # ===== ขวา: ฟอร์ม (เนื้อหาเดิม ย้ายมาวางที่นี่) =====
        right = Frame(wrapper, bg=BG)
        right.grid(row=0, column=1, sticky="nsew", padx=(24, 20), pady=20)


        Label(right, text="Username", fg=ACCENT, bg=BG,
              font=("Segoe UI", 22, "bold")).pack(anchor="w")
        u_wrap, self.u = pill_entry(right, "Enter Username", width=34)
        u_wrap.pack(fill="x", pady=(0, 14))

        Label(right, text="Password", fg=ACCENT, bg=BG,
              font=("Segoe UI", 22, "bold")).pack(anchor="w")
        p_wrap, self.p = pill_password(right, "Enter Password", width=34)
        p_wrap.pack(fill="x", pady=(0, 10))

        tools = Frame(right, bg=BG)
        tools.pack(fill="x", pady=(0, 14))
        Button(tools, text="ลืมรหัสผ่าน?", relief="flat", bg=BG, fg="#2563eb",
               activebackground=BG, activeforeground="#1d4ed8",
               cursor="hand2", command=self.forgot_password
        ).pack(side="right")

        # ปุ่ม LOGIN ใหญ่ขึ้น
        btns = Frame(right, bg=BG); btns.pack(pady=(8, 0))
        OutlineButton(btns, "LOGIN", command=self.do_login, w=240, h=60).pack(side="left")

    def do_login(self):
        u, p = self.u.get().strip(), self.p.get().strip()
        if u in ("Enter Username", "") or p in ("Enter Password", ""):
            messagebox.showwarning("เข้าสู่ระบบ", "กรอก Username/Password"); return
        row = self.app.db(
            "SELECT id,username,password_hash,role,full_name FROM users WHERE username=?",
            (u,), one=True
        )
        if row and row[2] == sha256(p):
            self.app.current_user = {"id": row[0], "username": row[1],
                                     "role": row[3], "full_name": row[4] or row[1]}
            messagebox.showinfo("เข้าสู่ระบบ", f"ยินดีต้อนรับ {self.app.current_user['full_name']}")
            self.app.show_home()
            self.app.update_admin_visibility()
            self.app.refresh_cart_badge()
            self.app.update_greeting()
        else:
            messagebox.showerror("เข้าสู่ระบบ", "บัญชีหรือรหัสผ่านไม่ถูกต้อง")

    def forgot_password(self):
        # ===== โมดัลกลางจอ =====
        win = Toplevel(self)
        win.title("ลืมรหัสผ่าน")
        win.resizable(False, False)
        win.configure(bg="#f3f4f6")

        W, H = 560, 420
        x = (win.winfo_screenwidth() // 2) - (W // 2)
        y = (win.winfo_screenheight() // 2) - (H // 2)
        win.geometry(f"{W}x{H}+{x}+{y}")

        # ทำให้เป็นโมดัล
        try:
            win.transient(self.winfo_toplevel())
            win.grab_set()
            win.focus_set()
        except:
            pass

        # ===== โครงกลางจอ =====
        outer = Frame(win, bg="#f3f4f6")
        outer.pack(fill="both", expand=True)
        outer.grid_rowconfigure(0, weight=1)
        outer.grid_rowconfigure(2, weight=1)
        outer.grid_columnconfigure(0, weight=1)
        outer.grid_columnconfigure(2, weight=1)

        # การ์ด
        card = Frame(outer, bg="#ffffff", highlightthickness=1, highlightbackground="#e5e7eb")
        card.grid(row=1, column=1, sticky="nsew", padx=28, pady=24)
        card.grid_rowconfigure(0, weight=0)  # head
        card.grid_rowconfigure(1, weight=1)  # container
        card.grid_rowconfigure(2, weight=0)  # footer
        card.grid_columnconfigure(0, weight=1)

        # หัวการ์ด
        head = Frame(card, bg="#ffffff")
        head.grid(row=0, column=0, sticky="ew", pady=(18, 8))
        Label(head, text="ลืมรหัสผ่าน", bg="#ffffff", fg="#111111",
            font=("Segoe UI", 20, "bold")).pack(anchor="center")

        # เนื้อหาที่สลับ (verify/reset)
        container = Frame(card, bg="#ffffff")
        container.grid(row=1, column=0, sticky="nsew", padx=28, pady=8)
        container.grid_columnconfigure(0, weight=1)

        # แถบปุ่มด้านล่าง (คงที่)
        footer = Frame(card, bg="#ffffff")
        footer.grid(row=2, column=0, sticky="ew", pady=(8, 18))

        def clear_views():
            for wdg in container.winfo_children():
                wdg.destroy()
            for wdg in footer.winfo_children():
                wdg.destroy()

        # ---------- หน้า 1: ยืนยันตัวตน ----------
        def render_verify():
            clear_views()

            form = Frame(container, bg="#ffffff")
            form.grid(row=0, column=0, sticky="n")

            Label(form, text="กรุณากรอกข้อมูลให้ตรงกับที่สมัคร",
                bg="#ffffff", fg="#6b7280", font=("Segoe UI", 10)).pack(pady=(0, 14))

            r1 = Frame(form, bg="#ffffff"); r1.pack(pady=6)
            Label(r1, text="Username", width=12, anchor="e", bg="#ffffff").pack(side="left", padx=(0, 8))
            e_user = Entry(r1, width=28); e_user.pack(side="left")

            r2 = Frame(form, bg="#ffffff"); r2.pack(pady=6)
            Label(r2, text="Email", width=12, anchor="e", bg="#ffffff").pack(side="left", padx=(0, 8))
            e_mail = Entry(r2, width=28); e_mail.pack(side="left")

            def do_verify():
                u = e_user.get().strip()
                m = e_mail.get().strip()

                # ✅ ไม่เช็คความยาว username
                row = self.app.db(
                    "SELECT id, IFNULL(email,'') FROM users WHERE username=?",
                    (u,), one=True
                )
                if not row:
                    messagebox.showerror("ลืมรหัสผ่าน", "ไม่พบบัญชีนี้"); return
                uid, em_in_db = row[0], row[1]

                if not em_in_db or em_in_db.lower() != m.lower():
                    messagebox.showerror("ลืมรหัสผ่าน", "อีเมลไม่ตรงกับบัญชี"); return

                # ควบคุม cooldown 30 วิ ต่อผู้ใช้
                self.app.db("""
                    CREATE TABLE IF NOT EXISTS reset_tokens(
                        user_id INTEGER PRIMARY KEY,
                        last_request TEXT NOT NULL
                    )
                """, commit=True)

                import datetime
                now = datetime.datetime.now()
                rec = self.app.db("SELECT last_request FROM reset_tokens WHERE user_id=?", (uid,), one=True)
                if rec:
                    last = datetime.datetime.fromisoformat(rec[0])
                    delta = (now - last).total_seconds()
                    if delta < 30:
                        messagebox.showinfo("ลืมรหัสผ่าน", f"ขอรีเซ็ตได้อีกครั้งใน {int(30 - delta)} วินาที")
                        return

                self.app.db("""
                    INSERT INTO reset_tokens(user_id, last_request) VALUES(?, ?)
                    ON CONFLICT(user_id) DO UPDATE SET last_request=excluded.last_request
                """, (uid, now.isoformat(timespec="seconds")), commit=True)

                render_reset(uid)

            # ปุ่ม (แสดงใน footer เสมอ)
            Button(footer, text="ตรวจสอบ", bg="#111111", fg="#ffffff",
                activebackground="#333333", relief="flat",
                padx=18, pady=10, command=do_verify).pack(anchor="center")

            e_user.focus_set()

        # ---------- หน้า 2: ตั้งรหัสใหม่ ----------
        def render_reset(uid: int):
            clear_views()

            form = Frame(container, bg="#ffffff")
            form.grid(row=0, column=0, sticky="n")

            Label(form, text="ตั้งรหัสผ่านใหม่อย่างน้อย 8 ตัวอักษร",
                bg="#ffffff", fg="#6b7280", font=("Segoe UI", 10)).pack(pady=(0, 14))

            r1 = Frame(form, bg="#ffffff"); r1.pack(pady=6)
            Label(r1, text="รหัสผ่านใหม่", width=12, anchor="e", bg="#ffffff").pack(side="left", padx=(0, 8))
            e_p1 = Entry(r1, width=28, show="*"); e_p1.pack(side="left")

            r2 = Frame(form, bg="#ffffff"); r2.pack(pady=6)
            Label(r2, text="ยืนยันรหัสผ่าน", width=12, anchor="e", bg="#ffffff").pack(side="left", padx=(0, 8))
            e_p2 = Entry(r2, width=28, show="*"); e_p2.pack(side="left")

            def do_reset():
                p1, p2 = e_p1.get().strip(), e_p2.get().strip()

                # ✅ ใช้ตัวตรวจเดิม: ต้อง ≥ 8 และห้ามมีอักขระไทย
                if not valid_password(p1):
                    messagebox.showwarning(
                        "ตั้งรหัสใหม่",
                        "รหัสผ่านต้องยาวอย่างน้อย 8 ตัวอักษร และห้ามมีอักขระภาษาไทย"
                    )
                    return

                if p1 != p2:
                    messagebox.showwarning("ตั้งรหัสใหม่", "รหัสผ่านทั้งสองไม่ตรงกัน")
                    return

                self.app.db("UPDATE users SET password_hash=? WHERE id=?",
                            (sha256(p1), uid), commit=True)
                messagebox.showinfo("ตั้งรหัสใหม่", "เปลี่ยนรหัสผ่านเรียบร้อย")
                win.destroy()

            # ===== ปุ่ม อยู่กลางจริง ๆ =====
            # ===== ปุ่ม อยู่กลาง =====
            btn_frame = Frame(footer, bg="#ffffff")
            btn_frame.pack(anchor="center")  # ✅ กึ่งกลาง

            # ✅ สลับตำแหน่งปุ่ม
            Button(btn_frame, text="ตั้งรหัสใหม่", bg="#111111", fg="#ffffff",
                activebackground="#333333", relief="flat",
                padx=18, pady=10, command=do_reset).pack(side="left", padx=6)

            Button(btn_frame, text="ย้อนกลับ", bg="#e5e7eb", relief="flat",
                padx=14, pady=10, command=render_verify).pack(side="left", padx=6)

            e_p1.focus_set()

        # เริ่มที่หน้า VERIFY
        render_verify()

def make_styled_menu(parent):
    m = Menu(
        parent,
        tearoff=0,
        background="#ffffff",
        foreground="#484848",
        activebackground="#5A5A5A",
        activeforeground="#000000",
        borderwidth=0,
        relief="flat"
    )

    try:
        m.configure(font=("Segoe UI", 10))
    except:
        pass

    m['disabledforeground'] = "#9ca3af"
    m['activeborderwidth'] = 0

    return m

class RegisterSplitPage(Frame):
    def __init__(self, parent, app, side_image_path=None):
        super().__init__(parent, bg=BG)
        self.app = app

 # --- วางโครง 2 คอลัมน์ กินครึ่ง : ครึ่ง ---
        wrapper = Frame(self, bg=BG)
        wrapper.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)

        # ให้หน้า (self) และ wrapper ยืดเต็ม
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ซ้าย/ขวา แบ่งคนละ 50%
        wrapper.grid_columnconfigure(0, weight=1, uniform="half")
        wrapper.grid_columnconfigure(1, weight=1, uniform="half")
        wrapper.grid_rowconfigure(0, weight=1)

        # ===== ซ้าย: ภาพ (ยืดเต็มครึ่งซ้าย) =====
        left = Frame(wrapper, bg="#0f0f0f")
        left.grid(row=0, column=0, sticky="nsew")

        # สร้าง label สำหรับภาพให้ยืดเต็ม
        self._left_img_label = Label(left, bg="#0f0f0f", bd=0, highlightthickness=0)
        self._left_img_label.pack(fill="both", expand=True)

        def _render_left_img(event=None, img_path=side_image_path):
            # กว้าง/สูงตามกรอบซ้ายจริง
            w = max(1, left.winfo_width())
            h = max(1, left.winfo_height())
            im = load_image_cover(img_path, w, h) if img_path else None
            if im:
                self._left_img_label.config(image=im)
                self._left_img_label.image = im
            else:
                self._left_img_label.config(image="", text=".", fg="#aaa")

        left.bind("<Configure>", _render_left_img)
        _render_left_img()
        # ===== ขวา: ฟอร์ม (คงหน้าตาเดิม) =====
        right = Frame(wrapper, bg=BG)
        right.grid(row=0, column=1, sticky="nsew", padx=(24, 20), pady=20)


        Label(right, text="Username", fg=ACCENT, bg=BG,
              font=("Segoe UI", 22, "bold")).pack(anchor="w")
        u_wrap, self.u = pill_entry(right, "Enter Username", width=34)
        u_wrap.pack(fill="x", pady=(0, 14))

        Label(right, text="Password", fg=ACCENT, bg=BG,
              font=("Segoe UI", 22, "bold")).pack(anchor="w")
        p_wrap, self.p = pill_password(right, "Enter Password", width=34)
        p_wrap.pack(fill="x", pady=(0, 14))

        Label(right, text="Full name", fg=ACCENT, bg=BG,
              font=("Segoe UI", 22, "bold")).pack(anchor="w")
        f_wrap, self.f = pill_entry(right, "Enter Full name", width=34)
        f_wrap.pack(fill="x", pady=(0, 18))
        Label(right, text="Email", fg=ACCENT, bg=BG,
            font=("Segoe UI", 22, "bold")).pack(anchor="w")
        e_wrap, self.e = pill_entry(right, "Enter Email", width=34)
        e_wrap.pack(fill="x", pady=(0, 14))

        Label(right, text="Phone", fg=ACCENT, bg=BG,
            font=("Segoe UI", 22, "bold")).pack(anchor="w")
        ph_wrap, self.ph = pill_entry(right, "Enter Phone Number", width=34)
        ph_wrap.pack(fill="x", pady=(0, 14))

        # ==== ปุ่มกด ====
        tools = Frame(right, bg=BG)
        tools.pack(pady=(0, 12))

        OutlineButton(tools, "SIGNUP", command=self.do_register,
                      w=240, h=60).pack(side="left")

                # ปุ่มขนาดใหญ่เหมือนหน้า Login
        OutlineButton(tools, "LOGIN", command=self.app.show_login, w=240, h=60) \
            .pack(side="left", padx=(12,0))

    def do_register(self):
        u = self.u.get().strip()
        p = self.p.get().strip()
        f = self.f.get().strip()
        e = self.e.get().strip()
        ph = self.ph.get().strip()

        # ✅ ตรวจช่องว่าง / placeholder
        if u in ("Enter Username", "", None) or p in ("Enter Password", "", None):
            messagebox.showwarning("สมัครสมาชิก", "กรอก Username และ Password ให้ครบ")
            return

        # ✅ ตรวจ Username: อังกฤษ/ตัวเลข/_ เท่านั้น และยาว ≥ 8
        if not valid_username(u):
            messagebox.showwarning(
                "สมัครสมาชิก",
                "Username ต้องเป็นอังกฤษ/ตัวเลข/_ เท่านั้น และยาวอย่างน้อย 8 ตัวอักษร"
            )
            return

        # ✅ ตรวจ Password: ยาว ≥ 8 และห้ามมีอักขระภาษาไทย
        if not valid_password(p):
            messagebox.showwarning(
                "สมัครสมาชิก",
                "Password ต้องยาวอย่างน้อย 8 ตัวอักษร และห้ามมีอักขระภาษาไทย"
            )
            return

        # ✅ ตรวจว่ากรอกชื่อและอีเมลครบ
        if f in ("Enter Full name", "", None):
            messagebox.showwarning("สมัครสมาชิก", "กรุณากรอกชื่อจริง (Full name)")
            return
        if e in ("Enter Email", "", None):
            messagebox.showwarning("สมัครสมาชิก", "กรุณากรอกอีเมล (Email)")
            return

        try:
            self.app.db(
                "INSERT INTO users(username,password_hash,role,full_name,email,phone) VALUES(?,?,?,?,?,?)",
                (u, sha256(p), 'user', f, e, ph),
                commit=True
            )
            messagebox.showinfo("สมัครสมาชิก", "สมัครสมาชิกสำเร็จ")
            self.app.show_login()
        except sqlite3.IntegrityError:
            messagebox.showerror("สมัครสมาชิก", "Username นี้ถูกใช้แล้ว")

class CartWindow:
    @staticmethod
    def open(app):
        win = Toplevel(app); win.title("ตะกร้าสินค้า"); win.geometry("900x560")

        frm = ttk.Frame(win); frm.pack(fill="both", expand=True, padx=10, pady=10)

        # ===== ตารางตะกร้า =====
        cols = ("pid","name","note","price","qty","sum")
        tree = ttk.Treeview(frm, columns=cols, show="headings", height=12, selectmode="browse")
        for col, txt, w in [
            ("pid","PID",70), ("name","สินค้า",260), ("note","หมายเหตุ",180),
            ("price","ราคา/ชิ้น",100), ("qty","จำนวน",80), ("sum","รวม",110)
        ]:
            tree.heading(col, text=txt); tree.column(col, width=w, stretch=False)
        tree.pack(fill="both", expand=True)
        def update_qty():
            sel = tree.focus()
            if not sel:
                return
            pid, name, note, price, oldq, s = tree.item(sel, "values")

            try:
                q = int(newq.get())
            except:
                messagebox.showerror("ตะกร้า", "จำนวนไม่ถูกต้อง")
                return

            if q <= 0:
                messagebox.showwarning("ตะกร้า", "จำนวนต้อง > 0")
                return

            stock = app.db(
                "SELECT stock FROM products WHERE id=?",
                (pid,),
                one=True
            )[0]

            if q > int(stock):
                messagebox.showerror("ตะกร้า", "เกินสต็อก")
                return

            uid = app.current_user["id"]

            app.db(
                "UPDATE carts SET qty=? WHERE user_id=? AND product_id=? AND COALESCE(note,'')=?",
                (q, uid, pid, note),
                commit=True
            )
            refresh()

        def remove_item():
            sel = tree.focus()
            if not sel:
                return

            pid, name, note, price, oldq, s = tree.item(sel, "values")
            uid = app.current_user["id"]

            app.db(
                "DELETE FROM carts WHERE user_id=? AND product_id=? AND COALESCE(note,'')=?",
                (uid, pid, note),
                commit=True
            )
            refresh()

        bottom = ttk.Frame(frm)
        bottom.pack(fill="x", pady=(4,2))
        
        newq = ttk.Entry(bottom, width=6)
        newq.pack(side="left", padx=5)

        ttk.Button(bottom, text="อัปเดตจำนวน", command=update_qty).pack(side="left", padx=3)
        ttk.Button(bottom, text="ลบออก", command=remove_item).pack(side="left", padx=3)

        # 🔴 ปุ่มสั่งซื้อ/ชำระเงิน ให้เปิดหน้าชำระเงินแบบในรูป
        ttk.Button(
            bottom,
            text="สั่งซื้อ / ชำระเงิน",
            command=lambda: PaymentWindow.open(app)
        ).pack(side="right")

        total_var = StringVar(value="รวม: 0.00 บาท")
        ttk.Label(frm, textvariable=total_var, font=("Segoe UI", 12, "bold")).pack(anchor="e", padx=6, pady=4)
    
        def refresh():
            uid = app.current_user["id"]
            rows = app.db("""
                SELECT p.id, p.name, COALESCE(c.note,''),
                    COALESCE(p.discount_price, p.price) AS price,
                    c.qty, (COALESCE(p.discount_price, p.price)*c.qty) AS s
                FROM carts c JOIN products p ON c.product_id=p.id
                WHERE c.user_id=? ORDER BY p.id DESC
            """,(uid,), all=True)
            tree.delete(*tree.get_children())
            tot = 0.0
            for r in rows:
                tree.insert("", "end", values=r); tot += float(r[5])
            total_var.set(f"รวม: {tot:,.2f} บาท")
            app.refresh_cart_badge()

        def create_order():
            uid = app.current_user["id"]
            cart = app.db("""
                SELECT p.id, COALESCE(p.discount_price, p.price) AS price,
                       c.qty, p.stock, COALESCE(c.note,'')
                FROM carts c JOIN products p ON c.product_id=p.id
                WHERE c.user_id=?
            """,(uid,), all=True)
            if not cart:
                messagebox.showwarning("ออเดอร์","ตะกร้าว่าง"); return
            for pid, price, qty, stock, note in cart:
                if qty > stock:
                    messagebox.showerror("ออเดอร์", f"PID {pid} เกินสต็อก"); return
            subtotal = sum(float(price)*int(qty) for pid,price,qty,stock,note in cart)
            vat = round(subtotal * 0.07, 2)
            grand_total = subtotal + vat

            now = datetime.datetime.now().isoformat(timespec="seconds")
            conn = get_conn(); cur = conn.cursor()
            cur.execute("""
                INSERT INTO orders(user_id,total,vat,grand_total,status,created_at)
                VALUES(?,?,?,?,?,?)
            """, (uid, subtotal, vat, grand_total, 'created', now))
            oid = cur.lastrowid
            for pid, price, qty, stock, note in cart:
                cur.execute("INSERT INTO order_items(order_id,product_id,qty,price) VALUES(?,?,?,?)",
                            (oid, pid, qty, price))
                cur.execute(
                "UPDATE products SET stock = stock - ? WHERE id=?",
                (qty, pid)
                )
            cur.execute("DELETE FROM carts WHERE user_id=?", (uid,))
            conn.commit(); conn.close()
            messagebox.showinfo("ออเดอร์", f"สร้างออเดอร์ #{oid} สำเร็จ ยอดรวม {grand_total:,.2f} บาท")
            refresh()

        refresh()

class PaymentWindow:
    """หน้าต่างชำระเงินแบบ Toplevel พร้อมนับถอยหลัง 1 ชม."""
    @staticmethod
    def open(app):
        import random, time
        from datetime import datetime, timedelta

        uid = app.current_user["id"]

        # ดึงรายการจากตะกร้า (รวมราคาหลังส่วนลด)
        items = app.db("""
            SELECT p.id,
                COALESCE(p.discount_price, p.price) AS price,
                c.qty,
                p.stock,
                COALESCE(c.note, '')
            FROM carts c
            JOIN products p ON p.id = c.product_id
            WHERE c.user_id=?
        """, (uid,), all=True)

        if not items:
            messagebox.showwarning("ชำระเงิน", "ตะกร้าว่าง")
            return

        # ตรวจสต๊อกก่อนสร้างออเดอร์
        total = 0.0
        for pid, price, qty, stock, note in items:
            if qty > stock:
                messagebox.showerror("ชำระเงิน", f"สินค้า ID {pid} สต๊อกไม่พอ")
                return
            total += float(price) * int(qty)

        # สร้างเลขอ้างอิง
        ref = f"QR-{random.randint(100000, 999999)}"

        # ✅ สร้างออเดอร์จริง + ตัดสต๊อก + ย้ายของจากตะกร้า → order_items
        now = datetime.now().isoformat(timespec="seconds")
        conn = get_conn()
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO orders(user_id,total,status,created_at,payment_ref)
            VALUES(?,?,?,?,?)
        """, (uid, total, 'pending', now, ref))
        oid = cur.lastrowid

        for pid, price, qty, stock, note in items:
            cur.execute("""
                INSERT INTO order_items(order_id,product_id,qty,price)
                VALUES(?,?,?,?)
            """, (oid, pid, qty, price))
            # ตัดสต๊อกทันที (จองของ)
            cur.execute("UPDATE products SET stock = stock - ? WHERE id=?", (qty, pid))

        # ล้างตะกร้าของ user นี้
        cur.execute("DELETE FROM carts WHERE user_id=?", (uid,))
        conn.commit()
        conn.close()

        app.refresh_cart_badge()

        order_no = oid  # ใช้ id จริงของออเดอร์

        # --- เวลาหมดอายุ (อีก 1 ชั่วโมง) ---
        if not getattr(app, "payment_expire_at", None):
            app.start_global_timer(3600)

        win = Toplevel(app)
        win.title("ข้อมูลการชำระเงิน")

        # ขนาดใหม่ให้คล้ายภาพตัวอย่าง (กว้างขึ้น)
        W, H = 480, 720
        x = (win.winfo_screenwidth() // 2) - (W // 2)
        y = (win.winfo_screenheight() // 2) - (H // 2)
        win.geometry(f"{W}x{H}+{x}+{y}")

        # เก็บรีเฟอเรนซ์ไว้
        win._img_cache = {}
        # ---------- ส่วนหัว ----------
        Header = Frame(win, bg="#ffffff")
        Header.pack(fill="x", padx=12, pady=10)
        Label(Header, text="ข้อมูลการชำระเงิน", bg="#ffffff", fg="#111111",
              font=("Segoe UI", 14, "bold")).pack(anchor="w")

        # แถวยอดรวม
        Row1 = Frame(win, bg="#ffffff"); Row1.pack(fill="x", padx=12, pady=(8,2))
        Label(Row1, text="ยอดชำระเงินทั้งหมด", bg="#ffffff", fg="#666666",
              font=("Segoe UI", 10)).pack(side="left")
        lbl_total = Label(Row1, text=f"฿{total:,.2f}", bg="#ffffff", fg="#ff3b30",
                          font=("Segoe UI", 11, "bold"))
        lbl_total.pack(side="right")

        # แถวนับถอยหลัง (ชำระภายใน 1 ชม.)
        Row2 = Frame(win, bg="#ffffff"); Row2.pack(fill="x", padx=12, pady=(2,8))
        Label(Row2, text="กรุณาชำระภายใน", bg="#ffffff", fg="#666666",
              font=("Segoe UI", 10)).pack(side="left")
        lbl_count = Label(Row2, text="", bg="#ffffff", fg="#d0021b",
                          font=("Segoe UI", 10, "bold"))
        lbl_count.pack(side="right")
        Row2b = Frame(win, bg="#ffffff"); Row2b.pack(fill="x", padx=12, pady=(0,8))
        lbl_deadline = Label(Row2b, text="", bg="#ffffff", fg="#666666", font=("Segoe UI", 10))
        lbl_deadline.pack(side="right")
        # เส้นคั่นเล็ก ๆ
        Frame(win, height=1, bg="#e5e5e5").pack(fill="x", padx=0, pady=(0,8))

        # ---------- โลโก้ Thai QR (แถบคราม) ----------
        Banner = Frame(win, bg="#124d8c"); Banner.pack(fill="x")
        Label(Banner, text="THAI QR PAYMENT", bg="#124d8c", fg="#ffffff",
            font=("Segoe UI", 11, "bold"), pady=8).pack()

        # ---------- QR Code ----------
        Body = Frame(win, bg="#ffffff")
        Body.pack(fill="x", padx=12, pady=10)   # ไม่ต้อง pack_propagate(False) ที่ Body

        # กล่องคุมขนาด QR ชัดเจน
        qr_box = Frame(Body, bg="#f8f8f8", width=240, height=240,
                    highlightbackground="#cccccc", highlightthickness=1)
        qr_box.pack(pady=(6, 2))
        qr_box.pack_propagate(False)  # กล่องนี้เท่านั้นที่ไม่ยอมขยาย/ยุบ

        qr_imgtk = None
        try:
            from PIL import Image, ImageTk
            PAD = 16
            MAX_W, MAX_H = 240 - PAD, 240 - PAD  # ให้มีระยะขอบในกล่อง
            img = Image.open(QR_IMAGE_PATH)      # ใส่พาธภาพของคุณ
            img.thumbnail((MAX_W, MAX_H), Image.LANCZOS)
            qr_imgtk = ImageTk.PhotoImage(img)
        except Exception:
            qr_imgtk = None

        if qr_imgtk:
            lbl_qr = Label(qr_box, image=qr_imgtk, bg="#f8f8f8")
            lbl_qr.place(relx=0.5, rely=0.5, anchor="center")  # จัดกลางกล่อง
            win._img_cache["qr"] = qr_imgtk  # กัน GC
        else:
            # placeholder ถ้าโหลดรูปไม่ได้
            Label(qr_box, text="QR IMAGE", bg="#f0f0f0", fg="#999999")\
                .place(relx=0.5, rely=0.5, anchor="center")

        Label(Body, text=f"฿{total:,.2f}", bg="#ffffff", fg="#ff3b30",
            font=("Segoe UI", 10, "bold")).pack(pady=(0,6))

        Label(Body, text="Elite petanque SHOP", bg="#ffffff", fg="#111111",
            font=("Segoe UI", 11)).pack()

        # ✅ เพิ่มชื่อบัญชีต่ออีกบรรทัด
        Label(Body, text="บัญชี: เสฎฐวุฒิ กลิ่นขจร", bg="#ffffff", fg="#444444",
            font=("Segoe UI", 10)).pack()

        # Order + Ref
        Meta = Frame(Body, bg="#ffffff"); Meta.pack(fill="x", pady=(12,6))
        Label(Meta, text=f"Order #  {order_no}", bg="#ffffff", fg="#111111",
              font=("Segoe UI", 10)).pack(side="left")
        Label(Meta, text=f"Ref  {ref}", bg="#ffffff", fg="#0b74de",
              font=("Segoe UI", 10, "bold")).pack(side="right")

        # ---------- ปุ่มด้านล่าง ----------
        Btns = Frame(win, bg="#ffffff")
        Btns.pack(side="bottom", fill="x", padx=12, pady=12)   # ✅ ตรึงไว้ด้านล่างเสมอ

        def do_upload():
            from tkinter import filedialog, messagebox
            from datetime import datetime

            path = filedialog.askopenfilename(
                title="อัปโหลดสลิป",
                filetypes=[("Images", "*.png;*.jpg;*.jpeg;*.webp;*.bmp;*.pdf"),
                        ("All files", "*.*")]
            )
            if not path:
                return

            # บันทึกลงตาราง payments เป็นสถานะรอตรวจสอบ
            now = datetime.now().isoformat(timespec="seconds")
            app.db(
                """
                INSERT INTO payments(order_id, slip_path, verify_status, uploaded_at)
                VALUES(?, ?, 'pending', ?)
                """,
                (oid, path, now),
                commit=True
            )

            # มีการอัปโหลดสลิปแล้ว -> ใช้ให้ปุ่มยืนยันทำงานได้
            win.has_slip = True
            confirm_btn.config(state="normal")

            messagebox.showinfo("อัปโหลดสลิป", "อัปโหลดสลิปเรียบร้อย (รอตรวจสอบ)")

        def do_confirm():
            from tkinter import messagebox

            # ต้องอัปโหลดสลิปก่อน
            if not getattr(win, "has_slip", False):
                messagebox.showwarning("ยืนยันการชำระเงิน", "กรุณาอัปโหลดสลิปก่อนยืนยันการชำระเงิน")
                return

            # ถ้าแอดมินจะเป็นคนอนุมัติจริง ๆ: ตรงนี้ถือเป็น "ยืนยันจากฝั่งลูกค้า"
            # เราจะเซ็ตเป็น 'paid' หรือคุณจะเปลี่ยนเป็น 'waiting_approve' แล้วให้แอดมินเปลี่ยนเป็น 'paid' ก็ได้
            app.db("UPDATE orders SET status='waiting_approve' WHERE id=?", (oid,), commit=True)

            messagebox.showinfo("ยืนยันการชำระเงิน", f"ระบบได้รับการชำระเงินสำหรับ Order #{oid} แล้ว")
            try:
                win.destroy()
            except:
                pass

        def do_cancel():
            from tkinter import messagebox
            if not messagebox.askyesno("ยกเลิกออเดอร์", "ต้องการยกเลิกคำสั่งซื้อนี้หรือไม่?"):
                return

            # ถ้าออเดอร์ยังไม่จ่ายจริง → คืนสต๊อก + ยกเลิก
            row = app.db("SELECT status FROM orders WHERE id=?", (oid,), one=True)
            if row and row[0] != 'paid':
                items = app.db("SELECT product_id, qty FROM order_items WHERE order_id=?",
                            (oid,), all=True)
                for pid, qty in items:
                    app.db("UPDATE products SET stock = stock + ? WHERE id=?",
                        (qty, pid), commit=True)
                app.db("UPDATE orders SET status='cancelled' WHERE id=?", (oid,), commit=True)

            try:
                win.destroy()
            except:
                pass

        # ปุ่ม 3 อัน: อัปโหลดสลิป / ยืนยัน / ยกเลิก
        btn_upload = Button(Btns, text="อัปโหลดสลิป", command=do_upload,
                            bg="#e0e0e0", fg="#000000", activebackground="#d5d5d5",
                            relief="flat", padx=10, pady=6)
        btn_upload.pack(side="left")

        confirm_btn = Button(
            Btns,
            text="ยืนยันการชำระเงิน",
            command=do_confirm,
            bg="#38c172",
            fg="#ffffff",
            activebackground="#2faa63",
            relief="flat",
            padx=10,
            pady=6,
            state="disabled"     # ✅ เริ่มปิดไว้ก่อน
        )
        confirm_btn.pack(side="left", padx=8)

        win.has_slip = False      # ✅ ยังไม่มีสลิปตอนเปิดหน้าต่าง

        btn_cancel = Button(Btns, text="ยกเลิกออเดอร์", command=do_cancel,
                            bg="#e3342f", fg="#ffffff", activebackground="#c92a26",
                            relief="flat", padx=10, pady=6)
        btn_cancel.pack(side="right")

        win.has_slip = False  # ธง: เริ่มยังไม่มีสลิป
        def _update_deadline_label():
            exp = getattr(app, "payment_expire_at", None)
            if exp:
                lbl_deadline.config(text=f"หมดเวลา  {exp.strftime('%d/%m/%Y %H:%M:%S')}")
            else:
                lbl_deadline.config(text="หมดเวลาแล้ว")

        # ✅ เรียกครั้งแรก (ตอนนี้ฟังก์ชันถูกประกาศแล้ว)
        _update_deadline_label()

        # แล้วค่อยตามด้วย tick() ที่เรียก _update_deadline_label()
        def tick():
            from datetime import datetime
            exp = getattr(app, "payment_expire_at", None)
            if not exp:
                lbl_count.config(text="หมดเวลาแล้ว", fg="#999999")
                _update_deadline_label()
                return

            remain = (exp - datetime.now()).total_seconds()
            if remain <= 0:
                lbl_count.config(text="หมดเวลาแล้ว", fg="#999999")
                _update_deadline_label()

                # ✅ ถ้ายังไม่จ่าย → คืนสต๊อก + mark expired
                row = app.db("SELECT status FROM orders WHERE id=?", (oid,), one=True)
                if row and row[0] != 'paid':
                    items = app.db("SELECT product_id, qty FROM order_items WHERE order_id=?",
                                (oid,), all=True)
                    for pid, qty in items:
                        app.db("UPDATE products SET stock = stock + ? WHERE id=?",
                            (qty, pid), commit=True)
                    app.db("UPDATE orders SET status='expired' WHERE id=?", (oid,), commit=True)

                return

            hrs = int(remain // 3600)
            mins = int((remain % 3600) // 60)
            secs = int(remain % 60)
            lbl_count.config(text=f"{hrs} ชั่วโมง {mins} นาที {secs} วินาที")
            _update_deadline_label()
            win.after(1000, tick)

        tick()

    @staticmethod
    def open_for_order(app, oid):
        """เปิดหน้าชำระเงินสำหรับออเดอร์ที่มีอยู่แล้ว (จาก 'การสั่งซื้อของฉัน')"""
        from datetime import datetime, timedelta
        from tkinter import Toplevel, Frame, Label, Button, messagebox
        from tkinter import ttk
        try:
            from PIL import Image, ImageTk
        except ImportError:
            Image = ImageTk = None

        # ----- ดึงข้อมูลออเดอร์ -----
        row = app.db(
            """
            SELECT id, total, IFNULL(vat, 0), IFNULL(grand_total, 0),
                IFNULL(payment_ref, ''), IFNULL(status, ''), IFNULL(created_at, '')
            FROM orders
            WHERE id=?
            """,
            (oid,),
            one=True
        )

        if not row:
            messagebox.showerror("ชำระเงิน", "ไม่พบคำสั่งซื้อ")
            return

        oid, total, vat, grand_total, ref, status, created_at = row

        # ถ้าเป็นออเดอร์เก่า (grand_total ยัง 0) ให้คำนวณใหม่จาก total
        if not grand_total:
            vat = round(float(total) * 0.07, 2)
            grand_total = float(total) + vat

        if (status or "").lower() in ("paid", "success"):
            messagebox.showinfo("ชำระเงิน", "คำสั่งซื้อนี้ชำระเงินแล้ว")
            return

        if not ref:
            ref = f"QR-{oid}-{datetime.now().strftime('%H%M%S')}"
            app.db(
                "UPDATE orders SET payment_ref=? WHERE id=?",
                (ref, oid),
                commit=True
            )

        try:
            if created_at:
                base_time = datetime.fromisoformat(created_at)
            else:
                base_time = datetime.now()
        except Exception:
            base_time = datetime.now()

        expire_at = base_time + timedelta(hours=1)

        # ----- สร้างหน้าต่าง -----
        win = Toplevel(app)
        win.title("ข้อมูลการชำระเงิน")
        win.geometry("380x680")
        win.configure(bg="#ffffff")

        W, H = 380, 680
        x = (win.winfo_screenwidth() // 2) - (W // 2)
        y = (win.winfo_screenheight() // 2) - (H // 2)
        win.geometry(f"{W}x{H}+{x}+{y}")

        win._img_cache = {}

        Header = Frame(win, bg="#ffffff")
        Header.pack(fill="x", padx=12, pady=10)

        Label(
            Header,
            text="ข้อมูลการชำระเงิน",
            bg="#ffffff",
            fg="#111111",
            font=("Segoe UI", 14, "bold")
        ).pack(anchor="w")
        # ---------- ข้อมูลยอด ----------
        info = Frame(win, bg="#ffffff")
        info.pack(fill="x", padx=12, pady=5)

        Label(info, text=f"ยอดสินค้า: {total:.2f} บาท", bg="#ffffff",
            font=("Segoe UI", 10)).pack(anchor="w")

        Label(info, text=f"VAT 7%: {vat:.2f} บาท", bg="#ffffff",
            font=("Segoe UI", 10)).pack(anchor="w")

        Label(info, text=f"รวมทั้งหมด: {grand_total:.2f} บาท",
            bg="#ffffff", fg="#e53935",
            font=("Segoe UI", 11, "bold")).pack(anchor="w")


        # ---------- QR ----------
        qr_frame = Frame(win, bg="#ffffff")
        qr_frame.pack(pady=15)

        Label(qr_frame,
            text="THAI QR PAYMENT",
            font=("Segoe UI", 10, "bold"),
            bg="#ffffff").pack()

        Label(qr_frame,
            text="(ตัวอย่าง QR)",
            bg="#ffffff").pack()

        Label(qr_frame,
            text=f"{grand_total:.2f} บาท",
            font=("Segoe UI", 12, "bold"),
            bg="#ffffff").pack()


        # ===== ปุ่มล่าง =====
        btn_bar = Frame(win, bg="#ffffff")
        btn_bar.pack(fill="x", padx=12, pady=(10, 12))

        def do_upload_slip():
            path = filedialog.askopenfilename(
                title="เลือกสลิปการโอนเงิน",
                filetypes=[
                    ("Image Files", "*.png;*.jpg;*.jpeg;*.webp"),
                    ("All Files", "*.*")
                ]
            )
            if not path:
                return

            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            app.db(
                """
                INSERT INTO payments(order_id, slip_path, verify_status, uploaded_at)
                VALUES(?, ?, 'pending', ?)
                ON CONFLICT(order_id)
                DO UPDATE SET
                    slip_path = excluded.slip_path,
                    verify_status = excluded.verify_status,
                    uploaded_at = excluded.uploaded_at
                """,
                (oid, path, now),
                commit=True
            )
            messagebox.showinfo("อัปโหลดสลิป", "อัปโหลดสลิปเรียบร้อย", parent=win)

        def do_confirm_payment():
            pay = app.db(
                "SELECT slip_path FROM payments WHERE order_id=?",
                (oid,),
                one=True
            )
            if not pay or not (pay[0] or "").strip():
                messagebox.showwarning("ยืนยันการชำระเงิน", "กรุณาอัปโหลดสลิปก่อน", parent=win)
                return

            app.db(
                "UPDATE orders SET status='waiting_approve' WHERE id=?",
                (oid,),
                commit=True
            )
            messagebox.showinfo("การชำระเงิน", "ส่งข้อมูลชำระเงินเรียบร้อย รอการตรวจสอบ", parent=win)
            win.destroy()

        def do_cancel_order():
            if not messagebox.askyesno("ยกเลิกออเดอร์", "ต้องการยกเลิกออเดอร์นี้ใช่หรือไม่?", parent=win):
                return

            app.db(
                "UPDATE orders SET status='cancelled' WHERE id=?",
                (oid,),
                commit=True
            )

            try:
                app.restore_stock_for_order(oid)
            except:
                pass

            messagebox.showinfo("ยกเลิกออเดอร์", "ยกเลิกออเดอร์เรียบร้อย", parent=win)
            win.destroy()

        Button(
            btn_bar,
            text="อัปโหลดสลิป",
            bg="#1976d2", fg="#ffffff",
            activebackground="#1565c0",
            relief="flat", padx=18, pady=8,
            cursor="hand2",
            command=do_upload_slip
        ).pack(side="left", padx=(0, 8))

        Button(
            btn_bar,
            text="ยืนยันการชำระเงิน",
            bg="#2e7d32", fg="#ffffff",
            activebackground="#1b5e20",
            relief="flat", padx=18, pady=8,
            cursor="hand2",
            command=do_confirm_payment
        ).pack(side="left", padx=8)

        Button(
            btn_bar,
            text="ยกเลิกออเดอร์",
            bg="#e53935", fg="#ffffff",
            activebackground="#c62828",
            relief="flat", padx=18, pady=8,
            cursor="hand2",
            command=do_cancel_order
        ).pack(side="right")
class CartPage(Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app

        # โครง 2 คอลัมน์
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=72, uniform="col")  # ซ้าย ~72%
        self.grid_columnconfigure(1, weight=28, uniform="col")  # ขวา ~28%

        # ซ้าย: รายการสินค้า (เลื่อนแนวตั้ง)
        left_wrap, self.left = make_scrollable(self)
        left_wrap.grid(row=0, column=0, sticky="nsew", padx=(20, 10), pady=10)

        self.right = Frame(self, bg=BG)
        self.right.grid(row=0, column=1, sticky="nsew", padx=(10, 20), pady=10)  # ← ให้ยืดเต็มพื้นที่

        # ตัวแปรควบคุมส่วนจ่ายเงิน
        self.total_label = None
        self.oid_var = StringVar(value="-")   # เลขออเดอร์
        self.ref_var = StringVar(value="-")   # รหัสอ้างอิงชำระเงิน (ตัวอย่าง)
        self._pay_area = None                 # เฟรมของปุ่มสลิป/ยืนยัน/ยกเลิก
        self.has_slip = False              # มีสลิปหรือยัง
        self.btn_confirm = None            # ปุ่ม "ยืนยันการชำระเงิน"
        self.btn_status = None

    # ---------------- UI: การ์ดสินค้าแต่ละชิ้น ----------------
    def _item_card(self, parent, pid, name, note, price, qty, img_path, desc):
        card = Frame(parent, bg=BG)
        card.pack(fill="x", pady=14)
        card.grid_columnconfigure(0, weight=0, minsize=320)
        card.grid_columnconfigure(1, weight=1)
        card.grid_columnconfigure(2, weight=0, minsize=140)

        # รูป
        imgbox = Frame(card, bg="#f3f4f6", width=320, height=200)
        imgbox.pack_propagate(False)
        imgbox.grid(row=0, column=0, rowspan=2, sticky="nw", padx=(0, 16))

        # ✅ เช็ครูปก่อนโหลด (fallback -> images/no_image.png)
        if not img_path or not os.path.exists(img_path):
            img_path = os.path.join("images", "no_image.png")

        pimg = load_image_cover(img_path, 320, 200)
        if pimg:
            L = Label(imgbox, image=pimg, bg="#f3f4f6")
            L.image = pimg          # ✅ เก็บ reference ครั้งเดียวพอ
            L.pack(expand=True, fill="both")
        else:
            Label(imgbox, text="[รูป]", bg="#f3f4f6", fg="#666")\
                .pack(expand=True, fill="both")
            
        # ข้อมูล
        info = Frame(card, bg=BG)
        info.grid(row=0, column=1, sticky="nw")

        Label(info, text=name, bg=BG, fg="#111", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        if note:
            Label(info, text=note, bg=BG, fg="#111", font=("Segoe UI", 13, "underline")).pack(anchor="w", pady=(2, 0))

        # เซลล์ราคาด้านขวา 
        price_cell = Frame(card, bg=BG, width=140)
        price_cell.grid(row=0, column=2, sticky="ne", padx=(16, 0))
        price_cell.grid_propagate(False)

        Label(price_cell, text=f"฿{float(price):,.2f}", bg=BG, fg="#111",
                font=("Segoe UI", 14, "bold"), anchor="e").pack(fill="x")

        # แถวล่าง: ลบ/ปรับจำนวน (ถ้า qty==1 ให้แสดง 🗑 แทนปุ่ม −)
        act = Frame(card, bg=BG)
        act.grid(row=1, column=1, sticky="w", pady=(10, 0))

        def remove():
            uid = self.app.current_user["id"]
            self.app.db("DELETE FROM carts WHERE user_id=? AND product_id=? AND COALESCE(note,'')=?",
                        (uid, pid, note or ""), commit=True)
            self.app.refresh_cart_badge()
            self.refresh()

        def set_qty(newq:int):
            if newq <= 0:
                return
            stock = self.app.db("SELECT stock FROM products WHERE id=?", (pid,), one=True)[0]
            if newq > int(stock):
                messagebox.showerror("ตะกร้า","เกินสต็อก"); return
            uid = self.app.current_user["id"]
            self.app.db("UPDATE carts SET qty=? WHERE user_id=? AND product_id=? AND COALESCE(note,'')=?",
                        (newq, uid, pid, note or ""), commit=True)
            self.app.refresh_cart_badge()
            self.refresh()

        # ✅ ถ้าเหลือ 1 ชิ้น → แสดงถังขยะแทนปุ่มลด
        if int(qty) <= 1:
            Button(act, text="🗑", relief="flat", bg="#e5e7eb", fg="#111",
                command=remove, width=3).pack(side="left", padx=(0, 8))
        else:
            Button(act, text="−", relief="flat", bg="#e5e7eb",
                command=lambda: set_qty(int(qty)-1), width=3).pack(side="left", padx=(0, 8))

        Label(act, text=str(qty), bg=BG, width=3, anchor="center").pack(side="left", padx=(0, 8))

        Button(act, text="+", relief="flat", bg="#e5e7eb",
            command=lambda: set_qty(int(qty)+1), width=3).pack(side="left")

    # ---------------- UI: แผงสรุป + ชำระเงิน ----------------
    def _summary_panel(self, total, items):
        # ล้างด้านขวา
        for w in self.right.winfo_children():
            w.destroy()

        self.right.grid_propagate(True)
        self.right.grid_columnconfigure(0, weight=1)

        # ---- หัวข้อ ----
        Label(self.right, text="สรุปข้อมูลการสั่งซื้อ", bg=BG, fg="#111",
            font=("Segoe UI", 20, "bold"))\
            .grid(row=0, column=0, sticky="w", pady=(0, 10))

        # ---- รายการสินค้า (ชื่อซ้าย / ราคาขวา) ----
        box = Frame(self.right, bg=BG)
        box.grid(row=1, column=0, sticky="we")

        # ซ้ายยืดเต็ม, ขวาคงความกว้าง (ให้ราคาเรียงขวาเป๊ะ)
        box.grid_columnconfigure(0, weight=1)           # ชื่อสินค้า
        box.grid_columnconfigure(1, weight=0, minsize=120)  # คอล์มราคาขวา

        if items:
            for r, (name, line_total) in enumerate(items):
                Label(
                    box, text=name, bg=BG, fg="#111",
                    font=("Segoe UI", 16, "bold"),  # ✅ ขยับขึ้นนิดเดียว ไม่ใหญ่เกิน
                    wraplength=260,                 # ✅ กันล้น
                    justify="left",
                    anchor="w"
                ).grid(row=r, column=0,
                    sticky="w", padx=(0, 12), pady=(4, 6))  # ✅ เพิ่มระยะห่างบนล่าง


                Label(
                    box, text=f"฿{line_total:,.2f}", bg=BG, fg="#111",
                    font=("Segoe UI", 14, "bold"), anchor="e"
                ).grid(row=r, column=1, sticky="e", pady=(0, 2))

        else:
            Label(box, text="ไม่มีสินค้า", bg=BG, fg="#6b7280")\
                .grid(row=0, column=0, sticky="w")

        # เส้นคั่นใต้รายการ
        ttk.Separator(self.right, orient="horizontal")\
            .grid(row=2, column=0, sticky="we", pady=(8, 6))

        # ---- คำนวณ VAT ----
        vat = round(total * 0.07, 2)
        grand_total = total + vat

        # ---- แสดงยอดก่อน VAT / VAT / รวม VAT ----
        sum_row = Frame(self.right, bg=BG)
        sum_row.grid(row=3, column=0, sticky="we", pady=(0, 12))
        sum_row.grid_columnconfigure(0, weight=1)
        sum_row.grid_columnconfigure(1, weight=0, minsize=120)

        # ยอดรวมก่อน VAT
        Label(
            sum_row, text="ยอดรวม (ก่อน VAT)", bg=BG, fg="#111",
            font=("Segoe UI", 11)
        ).grid(row=0, column=0, sticky="w")
        Label(
            sum_row, text=f"฿{total:,.2f}", bg=BG, fg="#111",
            font=("Segoe UI", 11)
        ).grid(row=0, column=1, sticky="e")

        # VAT 7%
        Label(
            sum_row, text="ภาษีมูลค่าเพิ่ม (7%)", bg=BG, fg="#111",
            font=("Segoe UI", 11)
        ).grid(row=1, column=0, sticky="w")
        Label(
            sum_row, text=f"฿{vat:,.2f}", bg=BG, fg="#111",
            font=("Segoe UI", 11)
        ).grid(row=1, column=1, sticky="e")

        # รวมทั้งสิ้น (รวม VAT)
        Label(
            sum_row, text="รวมทั้งสิ้น (รวม VAT)", bg=BG, fg="#111",
            font=("Segoe UI", 12, "bold")
        ).grid(row=2, column=0, sticky="w", pady=(4, 0))

        self.total_label = Label(
            sum_row, text=f"฿{grand_total:,.2f}",
            bg=BG, fg="#e53935",
            font=("Segoe UI", 14, "bold")
        )
        self.total_label.grid(row=2, column=1, sticky="e", pady=(4, 0))

        # ---- ปุ่มสั่งซื้อ (เต็มความกว้าง) ----
        Button(
            self.right, text="สั่งซื้อสินค้า",
            bg="#000000", fg="#ffffff",
            activebackground="#333333", relief="flat",
            font=("Segoe UI", 16, "bold"), padx=30, pady=18,
            command=self.app.open_payment_window
        ).grid(row=4, column=0, sticky="we", pady=(8, 12))

    # ---------------- Logic: ชำระเงินในหน้าเดียว ----------------
    def _create_order_if_needed(self):
        uid = self.app.current_user["id"]
        cart = self.app.db("""
            SELECT p.id, COALESCE(p.discount_price, p.price) AS price,
                c.qty, p.stock, COALESCE(c.note,'')
            FROM carts c JOIN products p ON c.product_id=p.id
            WHERE c.user_id=?
        """, (uid,), all=True)

        if not cart:
            messagebox.showwarning("ชำระเงิน", "ตะกร้าว่าง")
            return None

        # เช็คสต๊อก
        for pid, price, qty, stock, note in cart:
            if int(qty) > int(stock):
                messagebox.showerror("ชำระเงิน", f"PID {pid} เกินสต็อก")
                return None

        net_total = sum(float(price) * int(qty) for pid, price, qty, stock, note in cart)
        vat = round(net_total * 0.07, 2)
        grand_total = net_total + vat

        now = datetime.datetime.now().isoformat(timespec="seconds")

        conn = get_conn()
        cur = conn.cursor()

        # บันทึกลง orders (ต้องมีคอลัมน์ vat และ grand_total แล้ว)
        cur.execute("""
            INSERT INTO orders(user_id, total, vat, grand_total, status, created_at)
            VALUES(?,?,?,?,?,?)
        """, (uid, net_total, vat, grand_total, 'created', now))
        oid = cur.lastrowid
        # รายการสินค้าในออเดอร์
        for pid, price, qty, stock, note in cart:
            cur.execute(
                "INSERT INTO order_items(order_id,product_id,qty,price) VALUES(?,?,?,?)",
                (oid, pid, qty, price)
            )

        # ล้างตะกร้า
        cur.execute("DELETE FROM carts WHERE user_id=?", (uid,))

        conn.commit()
        conn.close()

        self.app.refresh_cart_badge()
        return oid

    def start_payment(self):
        # ต้องล็อกอินก่อน
        if not self.app.current_user:
            messagebox.showinfo("ชำระเงิน", "กรุณาเข้าสู่ระบบก่อนทำรายการ")
            return

        # สร้างออเดอร์จากตะกร้า
        oid = self._create_order_if_needed()
        if not oid:
            # ถ้าตะกร้าว่าง / สต๊อกไม่พอ จะ return None มาจาก _create_order_if_needed()
            return

        # สร้าง Ref ถ้ายังไม่มี
        ref = f"QR-{oid}-{datetime.datetime.now().strftime('%H%M%S')}"
        self.app.db(
            "UPDATE orders SET payment_ref=? WHERE id=?",
            (ref, oid),
            commit=True
        )

        # เก็บค่าไว้ใช้ในหน้าต่างอื่น
        self.oid_var.set(str(oid))
        self.ref_var.set(ref)
        self.has_slip = False

        # ล้างตะกร้าฝั่งซ้ายให้บอกว่ามีการสร้างออเดอร์แล้ว
        for w in self.left.winfo_children():
            w.destroy()
        Label(
            self.left,
            text="ตะกร้าว่าง (สร้างออเดอร์แล้ว)",
            bg=BG, fg="#6b7280"
        ).pack(pady=30)

        # ✅ เปิดหน้าต่าง THAI QR PAYMENT ทันที
        PaymentWindow.open_for_order(self.app, oid)

        # รีเฟรช badge ตะกร้า / คำสั่งซื้อของฉัน
        self.app.refresh_cart_badge()

    def _build_pay_area(self, parent):
        if self._pay_area and self._pay_area.winfo_exists():
            self._pay_area.destroy()

        self._pay_area = Frame(parent, bg=BG)
        self._pay_area.grid(row=6, column=0, sticky="we", pady=(4,0))  # ให้กินเต็มคอลัมน์ขวา

        if self.oid_var.get() == "-" or self.ref_var.get() == "-":
            return

        lab = Frame(self._pay_area, bg=BG); lab.pack(fill="x", pady=(4,6))
        Label(lab, text="ข้อมูลการชำระเงิน", bg=BG, fg="#111", font=("Segoe UI", 12, "bold"))\
            .pack(anchor="w")

        row = Frame(self._pay_area, bg=BG); row.pack(fill="x")
        Label(row, text="Order #", bg=BG, fg="#111").pack(side="left")
        Label(row, textvariable=self.oid_var, bg=BG, fg="#111", font=("Segoe UI", 10, "bold"))\
            .pack(side="left", padx=(6,16))
        Label(row, text="Ref", bg=BG, fg="#111").pack(side="left")
        Label(row, textvariable=self.ref_var, bg=BG, fg="#111", font=("Segoe UI", 10, "bold"))\
            .pack(side="left", padx=(6,0))

        btns = Frame(self._pay_area, bg=BG); btns.pack(fill="x", pady=(10,0))

        Button(btns, text="อัปโหลดสลิป", bg="#e5e7eb", relief="flat",
            command=self.upload_slip).pack(side="left")

        # ✅ เก็บอ้างอิงปุ่มไว้ใน self และเริ่มต้นปิดไว้ก่อน
        self.btn_confirm = Button(
            btns, text="ยืนยันการชำระเงิน",
            bg="#16a34a", fg="white", activebackground="#15803d",
            relief="flat", command=self.confirm_payment,
            state=("normal" if self.has_slip else "disabled")
        )
        self.btn_confirm.pack(side="left", padx=8)

        Button(btns, text="ยกเลิกออเดอร์", bg="#ef4444", fg="white",
            activebackground="#b91c1c", relief="flat",
            command=self.cancel_payment).pack(side="left")
        # --- แสดงปุ่ม “สถานะการชำระเงิน” เฉพาะเมื่อ order เป็น paid ---
        # ทำลายปุ่มเก่าถ้ามี (กันซ้ำ)
        if self.btn_status and self.btn_status.winfo_exists():
            self.btn_status.destroy()
            self.btn_status = None

        try:
            oid_int = int(self.oid_var.get()) if self.oid_var.get() != "-" else None
        except:
            oid_int = None

        if oid_int:
            row = self.app.db("SELECT status FROM orders WHERE id=?", (oid_int,), one=True)
            if row and (row[0] or "").lower() == "paid":
                self.btn_status = Button(
                    btns, text="สถานะการชำระเงิน",
                    bg="#0ea5e9", fg="white", activebackground="#0284c7",
                    relief="flat", padx=10, pady=6,
                    command=self.view_payment_status
                )
                # วางไว้ด้านขวาให้เด่น
                self.btn_status.pack(side="right", padx=(8,0))
    def upload_slip(self):
        if self.oid_var.get() == "-" or self.ref_var.get() == "-":
            messagebox.showinfo("อัปโหลดสลิป", "กรุณา 'สร้าง QR' ก่อน"); return

        oid = int(self.oid_var.get())
        path = filedialog.askopenfilename(
            title="เลือกไฟล์สลิป",
            filetypes=[("Images", "*.png;*.jpg;*.jpeg;*.webp;*.bmp;*.pdf"),
                    ("All files", "*.*")]
        )
        if not path:
            return

        now = datetime.datetime.now().isoformat(timespec="seconds")
        self.app.db(
            "INSERT INTO payments(order_id,slip_path,verify_status,uploaded_at) VALUES(?,?,'pending',?)",
            (oid, path, now),
            commit=True
        )

        # ✅ มีสลิปแล้ว → เปิดปุ่มยืนยัน
        self.has_slip = True
        if self.btn_confirm and self.btn_confirm.winfo_exists():
            self.btn_confirm.config(state="normal")

        messagebox.showinfo("อัปโหลด", "อัปโหลดสลิปแล้ว (สถานะ: pending)")

    def confirm_payment(self):
        if self.oid_var.get() == "-":
            messagebox.showinfo("ยืนยันการชำระเงิน", "ยังไม่มีออเดอร์"); return

        oid = int(self.oid_var.get())

        # ✅ ต้องมีสลิปก่อน (เช็กจากธงและฐานข้อมูลสำรอง)
        has = bool(self.has_slip)
        if not has:
            row = self.app.db("SELECT 1 FROM payments WHERE order_id=? LIMIT 1", (oid,), one=True)
            has = bool(row)

        if not has:
            messagebox.showwarning("ยืนยันการชำระเงิน", "กรุณาอัปโหลดสลิปก่อนยืนยันการชำระเงิน")
            return

        self.app.db("UPDATE orders SET status='paid' WHERE id=?", (oid,), commit=True)
        messagebox.showinfo("ยืนยันการชำระเงิน", f"ยืนยันการชำระเงินสำหรับ Order #{oid} แล้ว")

        # ⭕️ ไม่รีเซ็ตค่า OID/REF เพื่อให้มีข้อมูลไปดูสถานะได้
        self.has_slip = False
        self._build_pay_area(self.right)   # วาดปุ่ม “สถานะการชำระเงิน” ให้โผล่
        
    def view_payment_status(self):
        """แสดงหน้าต่างรายละเอียดสถานะชำระเงินของออเดอร์ล่าสุดที่กำลังดูอยู่"""
        if self.oid_var.get() == "-":
            messagebox.showinfo("สถานะการชำระเงิน", "ยังไม่มีหมายเลขออเดอร์"); 
            return
        oid = int(self.oid_var.get())
        ref = self.ref_var.get()

        # ดึงข้อมูลออเดอร์ + ยอดรวม + เวลา + สถานะ
        row = self.app.db(  
            "SELECT id, user_id, total, status, created_at, IFNULL(payment_ref,'') "
            "FROM orders WHERE id=?",
            (oid,), one=True
        )
        if not row:
            messagebox.showwarning("สถานะการชำระเงิน", f"ไม่พบ Order #{oid}")
            return

        order_id, user_id, total, status, created_at, payment_ref = row

        # ลองค้นสลิปล่าสุด (ถ้ามี)
        slip_row = self.app.db(
            "SELECT slip_path, verify_status, uploaded_at "
            "FROM payments WHERE order_id=? ORDER BY uploaded_at DESC LIMIT 1",
            (oid,), one=True
        )

        # --- สร้างหน้าต่างสถานะ ---
        win = Toplevel(self)
        win.title(f"สถานะการชำระเงิน – Order #{oid}")
        win.resizable(False, False)

        # จัดกลางจอ
        W, H = 420, 300
        x = (win.winfo_screenwidth() // 2) - (W // 2)
        y = (win.winfo_screenheight() // 2) - (H // 2)
        win.geometry(f"{W}x{H}+{x}+{y}")

        wrap = Frame(win, bg=BG); wrap.pack(fill="both", expand=True, padx=16, pady=16)

        Label(wrap, text=f"Order #{order_id}", bg=BG, fg="#111", font=("Segoe UI", 14, "bold")).pack(anchor="w")
        Label(wrap, text=f"Ref: {payment_ref or ref}", bg=BG, fg="#111").pack(anchor="w", pady=(2,0))
        Label(wrap, text=f"ยอดรวม: ฿{float(total):,.2f}", bg=BG, fg="#111").pack(anchor="w")
        Label(wrap, text=f"สถานะ: {status.upper()}", bg=BG, fg=("#16a34a" if status=='paid' else "#a16207"),
            font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(4,0))
        Label(wrap, text=f"สร้างเมื่อ: {created_at}", bg=BG, fg="#444").pack(anchor="w", pady=(2,8))

        if slip_row:
            slip_path, verify_status, uploaded_at = slip_row
            Label(wrap, text=f"สลิปล่าสุด: {verify_status} (อัปโหลด: {uploaded_at})", bg=BG, fg="#111").pack(anchor="w")
            Label(wrap, text=f"ไฟล์: {slip_path}", bg=BG, fg="#6b7280", wraplength=380, justify="left").pack(anchor="w")
        else:
            Label(wrap, text="ยังไม่มีสลิปที่อัปโหลด", bg=BG, fg="#6b7280").pack(anchor="w")

        Button(wrap, text="ปิด", command=win.destroy, bg="#e5e7eb", relief="flat", padx=10, pady=6)\
            .pack(anchor="e", pady=(12,0))

    def cancel_payment(self):
        if self.oid_var.get() == "-":
            return
        oid = int(self.oid_var.get())
        self.app.db("UPDATE orders SET status='cancelled' WHERE id=?", (oid,), commit=True)
        messagebox.showinfo("ยกเลิกออเดอร์", f"ยกเลิก Order #{oid} แล้ว")
        self.oid_var.set("-"); self.ref_var.set("-")
        self._build_pay_area(self.right)
    def refresh(self):

        # ลบรายการเดิม
        for w in self.left.winfo_children():
            w.destroy()

        uid = self.app.current_user["id"]

        rows = self.app.db("""
            SELECT p.id,
                p.name,
                COALESCE(c.note,''),
                COALESCE(p.discount_price,p.price),
                c.qty,
                p.image_path,
                p.description
            FROM carts c
            JOIN products p ON c.product_id=p.id
            WHERE c.user_id=?
        """,(uid,), all=True)

        total = 0
        items = []

        for pid,name,note,price,qty,img,desc in rows:

            line_total = float(price) * int(qty)

            total += line_total
            items.append((name,line_total))

            # สร้างการ์ดสินค้า
            self._item_card(
                self.left,
                pid,
                name,
                note,
                price,
                qty,
                img,
                desc
            )

        # แสดงสรุปด้านขวา
        self._summary_panel(total, items)
class AdminPage(Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        self.editing_id = None  # None = เพิ่มใหม่, not None = โหมดแก้ไข

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=10, pady=10)

        # ====================== TAB: สินค้า ======================
        tab_p = ttk.Frame(nb); nb.add(tab_p, text="สินค้า")

        # Toolbar
        top = ttk.Frame(tab_p); top.pack(fill="x", pady=6)
        ttk.Button(top, text="รีเฟรช", command=self.refresh).pack(side="left", padx=3)
        ttk.Button(top, text="เพิ่มสินค้า", command=lambda: self.open_form(edit=False)).pack(side="left", padx=3)
        ttk.Button(top, text="แก้ไข", command=lambda: self.open_form(edit=True)).pack(side="left", padx=3)
        ttk.Button(top, text="ลบ/กู้คืน", command=self.toggle_delete).pack(side="left", padx=3)
        ttk.Button(top, text="ตั้งเป็นแนะนำ", command=lambda: self.set_featured(True)).pack(side="left", padx=3)
        ttk.Button(top, text="ยกเลิกแนะนำ", command=lambda: self.set_featured(False)).pack(side="left", padx=3)
        ttk.Button(top, text="ตั้งลดราคา…", command=self.set_discount).pack(side="left", padx=3)
        ttk.Button(top, text="ยกเลิกลดราคา", command=self.clear_discount).pack(side="left", padx=3)

        # ตารางหลัก
        cols = ("id","name","brand","category","price","stock","del","feat","desc","img","disc")
        self.tree_active = ttk.Treeview(tab_p, columns=cols, show="headings", height=12, selectmode="browse")
        for col, txt, w in [
            ("id","ID",60), ("name","ชื่อ",220), ("brand","แบรนด์",140),
            ("category","หมวด",160), ("price","ราคา",90), ("stock","สต็อก",80),
            ("del","ลบ?",60), ("feat","แนะนำ",70), ("desc","รายละเอียด",280),
            ("img","image_path",220), ("disc","ลดเหลือ",90)
        ]:
            self.tree_active.heading(col, text=txt)
            self.tree_active.column(col, width=w, stretch=False)
        self.tree_active.pack(fill="both", expand=True)

        ttk.Separator(tab_p, orient="horizontal").pack(fill="x", pady=6)
        Label(tab_p, text="สินค้าที่ถูกลบ", anchor="w", font=("Segoe UI", 10, "bold")).pack(anchor="w")

        # ตารางลบแล้ว
        self.tree_deleted = ttk.Treeview(tab_p, columns=cols, show="headings", height=6, selectmode="browse")
        for col, txt, w in [
            ("id","ID",60), ("name","ชื่อ",220), ("brand","แบรนด์",140),
            ("category","หมวด",160), ("price","ราคา",90), ("stock","สต็อก",80),
            ("del","ลบ?",60), ("feat","แนะนำ",70), ("desc","รายละเอียด",280),
            ("img","image_path",220), ("disc","ลดเหลือ",90)
        ]:
            self.tree_deleted.heading(col, text=txt)
        self.tree_deleted.tag_configure("deleted", foreground="#8c8c8c", font=("Segoe UI", 9, "italic"))
        self.tree_deleted.pack(fill="x", expand=False, pady=(2,0))

        # ---------------- ฟอร์มฝังด้านล่าง ----------------
        # ✅ ฟอร์ม + สกอลเดียว เลื่อนทั้งชุด ไม่จม ไม่ทับ
        wrap, form = make_scrollable(tab_p)
        wrap.pack(fill="both", expand=True, pady=10)

        form = ttk.LabelFrame(form, text="ฟอร์มสินค้า")
        form.pack(fill="both", expand=True)

        # วางไว้หลังสร้าง form เสร็จ (ก่อนสร้างวิดเจ็ตแถว 4–6 ก็ได้)
        form.grid_columnconfigure(2, weight=1)
        form.grid_columnconfigure(3, weight=1)

        # ✅ กันไม่ให้ทับกัน
        form.grid_columnconfigure(1, weight=1)
        form.grid_rowconfigure(5, weight=1, minsize=120)

        # แถว 1
        ttk.Label(form, text="ชื่อสินค้า").grid(row=0, column=0, sticky="e", padx=6, pady=4)
        self.f_name = ttk.Entry(form, width=40); self.f_name.grid(row=0, column=1, sticky="w", padx=6, pady=4)

        ttk.Label(form, text="แบรนด์").grid(row=0, column=2, sticky="e", padx=6, pady=4)
        self.f_brand = ttk.Entry(form, width=28); self.f_brand.grid(row=0, column=3, sticky="w", padx=6, pady=4)

        # แถว 2
        ttk.Label(form, text="หมวด").grid(row=1, column=0, sticky="e", padx=6, pady=4)
        self.f_cat = ttk.Combobox(form, width=37,
            values=["ลูกเปตอง","อุปกรณ์วัดระยะ","ลูกแก่น","อุปกรณ์เสริมอื่นๆ"])
        self.f_cat.grid(row=1, column=1, sticky="w", padx=6, pady=4)

        ttk.Label(form, text="ราคา").grid(row=1, column=2, sticky="e", padx=6, pady=4)
        self.f_price = ttk.Entry(form, width=12); self.f_price.grid(row=1, column=3, sticky="w", padx=6, pady=4)

        # แถว 3
        ttk.Label(form, text="สต็อก").grid(row=2, column=0, sticky="e", padx=6, pady=4)
        self.f_stock = ttk.Entry(form, width=12); self.f_stock.grid(row=2, column=1, sticky="w", padx=6, pady=4)

        ttk.Label(form, text="ลดเหลือ").grid(row=2, column=2, sticky="e", padx=6, pady=4)
        self.f_disc = ttk.Entry(form, width=12); self.f_disc.grid(row=2, column=3, sticky="w", padx=6, pady=4)

        # แถว 4 (แก้ใหม่)
        ttk.Label(form, text="image_path").grid(row=3, column=0, sticky="e", padx=6, pady=4)

        self.f_img = ttk.Entry(form, width=60)
        self.f_img.grid(row=3, column=1, columnspan=2, sticky="we", padx=6, pady=4)

        ttk.Button(form, text="เลือกภาพ…", command=self._choose_img)\
            .grid(row=3, column=3, sticky="w", padx=0, pady=4)

        # แถว 4: รูปเพิ่มเติม
        ttk.Label(form, text="รูปเพิ่มเติม").grid(row=4, column=0, sticky="ne", padx=6, pady=4)

        extra_frame = ttk.Frame(form)
        extra_frame.grid(row=4, column=1, columnspan=3, sticky="w", padx=6, pady=2)

        self.extra_imgs = [None, None, None, None]  # ✅ รวม 4 ตำแหน่ง

        self.extra_labels = []
        for i in range(4):
            row = ttk.Frame(extra_frame)
            row.pack(anchor="w", pady=1)

            ttk.Label(row, text=f"{i+1}.").pack(side="left")

            def make_choose_fn(idx=i):
                return lambda: self._choose_single_extra(idx)

            ttk.Button(row, text="เลือกรูป…", command=make_choose_fn(i)).pack(side="left", padx=4)

            lbl = ttk.Label(row, text="(ยังไม่เลือก)", width=40)
            lbl.pack(side="left")
            self.extra_labels.append(lbl)

        # แถว 5 (รายละเอียด)
        ttk.Label(form, text="รายละเอียด").grid(row=5, column=0, sticky="ne", padx=6, pady=(6,4))

        # ✅ ห่อกล่องข้อความในเฟรม เพื่อทำระยะห่างและสกอลล์บาร์ได้ง่าย
        desc_wrap = ttk.Frame(form)
        desc_wrap.grid(row=5, column=1, columnspan=3, sticky="nsew", padx=6, pady=(10,8))  # <- 10px ดันลง ไม่ให้ชนเส้นบน

        # สกอลล์บาร์แนวตั้ง (ถ้าอยากได้)
        ys = ttk.Scrollbar(desc_wrap, orient="vertical")
        ys.pack(side="right", fill="y")

        # กล่องข้อความ: เส้นขอบแบบ solid จะไม่ดู “จม”
        self.f_desc = Text(
            desc_wrap, width=60, height=6,
            relief="solid", borderwidth=1, wrap="word", yscrollcommand=ys.set
        )
        self.f_desc.pack(side="left", fill="both", expand=True)
        ys.config(command=self.f_desc.yview)

        # ปุ่มฟอร์มลงไปแถวถัดไป (row=6)
        # ✅ ปุ่มบันทึก + ล้างฟอร์ม กลับมาปรากฎ
        btn_bar = ttk.Frame(form)
        btn_bar.grid(row=999, column=0, columnspan=4, sticky="e", padx=6, pady=10)

        ttk.Button(btn_bar, text="บันทึก", command=self.save).pack(side="right", padx=6)
        ttk.Button(btn_bar, text="ล้างฟอร์ม", command=self.clear_form).pack(side="right", padx=6)


        # ====================== TAB: ตรวจสลิป ======================
        tab_v = ttk.Frame(nb); nb.add(tab_v, text="ตรวจสลิป")
        topv = ttk.Frame(tab_v); topv.pack(fill="x", pady=6)
        ttk.Button(topv, text="รีเฟรช", command=self.refresh).pack(side="left", padx=3)
        ttk.Button(topv, text="อนุมัติ", command=lambda: self.verify(True)).pack(side="left", padx=3)
        ttk.Button(topv, text="ปฏิเสธ", command=lambda: self.verify(False)).pack(side="left", padx=3)
        ttk.Button(topv, text="ดูสลิป", command=self.view_slip).pack(side="left", padx=3)
        cols_v = ("pid","oid","slip","status","uploaded")
        self.tree_pay = ttk.Treeview(tab_v, columns=cols_v, show="headings", height=14)
        for col, txt, w in [
            ("pid","ID",60), ("oid","Order #",90), ("slip","ไฟล์สลิป",320),
            ("status","สถานะ",120), ("uploaded","อัปโหลดเมื่อ",160)
        ]:
            self.tree_pay.heading(col, text=txt)
            self.tree_pay.column(col, width=w, stretch=False)
        self.tree_pay.pack(fill="both", expand=True)

        self.tree_pay.bind("<Double-1>", self.open_order_detail)

        self.extra_imgs = [None, None, None, None]
        # โหลดข้อมูลครั้งแรก
        self.refresh()
        self.tab_summary = tk.Frame(nb, bg="#ffffff")
        nb.add(self.tab_summary, text="สรุปคำสั่งซื้อ")
        self.build_order_summary_tab(self.tab_summary)
    # =============== Helpers ===============
    def _get_selected(self):
        """คืนค่า (tree, values as tuple) จากแถวที่เลือก
           ลองอ่านจาก active ก่อน ถ้าไม่มีค่อยไปดูตารางล่าง"""
        sel = self.tree_active.focus()
        if sel:
            return self.tree_active, self.tree_active.item(sel, "values")
        sel = self.tree_deleted.focus()
        if sel:
            return self.tree_deleted, self.tree_deleted.item(sel, "values")
        return None, None

    def clear_form(self, keep_id=False):
        if not keep_id:
            self.editing_id = None

        for e in (self.f_name, self.f_brand, self.f_price, self.f_stock, self.f_img):
            e.delete(0, END)
        self.f_cat.set("")
        self.f_disc.delete(0, END)
        self.f_desc.delete("1.0", END)
        self.extra_imgs = [None, None, None, None]
        for lbl in getattr(self, "extra_labels", []):
            lbl.config(text="(ยังไม่เลือก)")
        if hasattr(self, "f_extra_hint"):
            self.f_extra_hint.config(text="(ยังไม่เลือก)")

    # =============== Core actions ===============
    def refresh(self):
        # -------- ตารางสินค้า --------
        rows = self.app.db("""
            SELECT id,
                IFNULL(name,''), IFNULL(brand,''), IFNULL(category,''),
                price, stock,
                is_deleted, is_featured,
                IFNULL(description,''), IFNULL(image_path,''),
                IFNULL(discount_price,'')
            FROM products
            ORDER BY id DESC
        """, all=True)

        # เคลียร์ของเก่า
        self.tree_active.delete(*self.tree_active.get_children())
        self.tree_deleted.delete(*self.tree_deleted.get_children())

        # เติมใหม่
        for r in rows:
            (pid, name, brand, cat, price, stock,
            is_del, is_feat, desc, img, disc) = r
            values = (pid, name, brand, cat, price, stock,
                    is_del, is_feat, desc, img, disc)
            if is_del:
                self.tree_deleted.insert(
                    "", "end", values=values, tags=("deleted",)
                )
            else:
                self.tree_active.insert("", "end", values=values)

        # -------- ตารางตรวจสลิป --------
        pays = self.app.db("""
            SELECT id, order_id, IFNULL(slip_path,''), IFNULL(verify_status,''), uploaded_at
            FROM payments
            ORDER BY id DESC
        """, all=True)

        self.tree_pay.delete(*self.tree_pay.get_children())

        for pid, oid, slip, status, uploaded in pays:

            if status == "pending":
                status_th = "รอทำรายการ"
            elif status == "approved":
                status_th = "อนุมัติ"
            elif status == "rejected":
                status_th = "ปฏิเสธ"
            else:
                status_th = "-"

            self.tree_pay.insert(
                "", "end",
                values=(pid, oid, slip, status_th, uploaded)
            )
    
    def view_slip(self, event=None):
        """เปิดดูรูปสลิปจากแถวที่เลือกในตารางตรวจสลิป"""
        import os
        import tkinter as tk
        from tkinter import messagebox

        sel = self.tree_pay.focus()
        if not sel:
            messagebox.showinfo("ดูสลิป", "กรุณาเลือกแถวที่ต้องการดูก่อน")
            return

        pid, oid, slip_path, status, uploaded = self.tree_pay.item(sel, "values")

        if not slip_path:
            messagebox.showinfo("ดูสลิป", "ยังไม่มีไฟล์สลิปสำหรับรายการนี้")
            return

        if not os.path.exists(slip_path):
            messagebox.showerror("ดูสลิป", f"ไม่พบไฟล์สลิปในเครื่องนี้:\n{slip_path}")
            return

        # สร้างหน้าต่างสำหรับแสดงสลิป
        win = tk.Toplevel(self)
        win.title(f"สลิปคำสั่งซื้อ #{oid}")
        win.configure(bg="#ffffff")

        try:
            # ถ้ามี Pillow ใช้แสดงรูป
            from PIL import Image, ImageTk
            img = Image.open(slip_path)
            img.thumbnail((900, 900))
            imgtk = ImageTk.PhotoImage(img)

            lbl = tk.Label(win, image=imgtk, bg="#ffffff")
            lbl.image = imgtk   # กัน GC
            lbl.pack(padx=10, pady=10)

        except Exception:
            # ถ้าเปิดผ่าน Pillow ไม่ได้ → เปิดด้วย viewer ของระบบแทน
            import webbrowser, pathlib
            webbrowser.open(pathlib.Path(slip_path).as_uri())
            win.destroy()
    def build_order_summary_tab(self, parent):
        import tkinter as tk
        from tkinter import ttk
        import datetime

        wrap = tk.Frame(parent, bg="#ffffff")
        wrap.pack(fill="both", expand=True, padx=10, pady=10)

        # ========= แถวตัวกรอง =========
        filter_bar = tk.Frame(wrap, bg="#ffffff")
        filter_bar.pack(fill="x", pady=(0, 8))

        tk.Label(filter_bar, text="ช่วงเวลา", bg="#ffffff", font=("Segoe UI", 10, "bold")).pack(side="left", padx=(0, 6))

        self.summary_mode = tk.StringVar(value="day")

        ttk.Radiobutton(filter_bar, text="รายวัน", variable=self.summary_mode, value="day").pack(side="left", padx=3)
        ttk.Radiobutton(filter_bar, text="รายเดือน", variable=self.summary_mode, value="month").pack(side="left", padx=3)
        ttk.Radiobutton(filter_bar, text="รายปี", variable=self.summary_mode, value="year").pack(side="left", padx=3)

        today = datetime.date.today()

        self.sum_day = tk.StringVar(value=f"{today.day:02d}")
        self.sum_month = tk.StringVar(value=f"{today.month:02d}")
        self.sum_year = tk.StringVar(value=str(today.year))

        ttk.Combobox(filter_bar, textvariable=self.sum_day, width=5, state="readonly",
                    values=[f"{i:02d}" for i in range(1, 32)]).pack(side="left", padx=3)
        ttk.Combobox(filter_bar, textvariable=self.sum_month, width=5, state="readonly",
                    values=[f"{i:02d}" for i in range(1, 13)]).pack(side="left", padx=3)
        ttk.Combobox(filter_bar, textvariable=self.sum_year, width=8, state="readonly",
                    values=[str(y) for y in range(today.year - 5, today.year + 1)]).pack(side="left", padx=3)

        ttk.Button(filter_bar, text="แสดงผล", command=self.load_order_summary).pack(side="left", padx=8)

        # ========= ตารางออเดอร์ =========
        box1 = tk.LabelFrame(wrap, text="รายการคำสั่งซื้อ", bg="#ffffff", font=("Segoe UI", 10, "bold"))
        box1.pack(fill="both", expand=True, pady=(0, 8))

        cols = ("order_id", "created_at", "username", "subtotal", "vat", "total", "payment_ref")
        self.tree_summary_orders = ttk.Treeview(box1, columns=cols, show="headings", height=10)

        self.tree_summary_orders.heading("order_id", text="Order ID")
        self.tree_summary_orders.heading("created_at", text="วันที่")
        self.tree_summary_orders.heading("username", text="ลูกค้า")
        self.tree_summary_orders.heading("subtotal", text="ยอดสุทธิ (ก่อน VAT)")
        self.tree_summary_orders.heading("vat", text="VAT")
        self.tree_summary_orders.heading("total", text="ยอดรวม")
        self.tree_summary_orders.heading("payment_ref", text="Ref No")

        self.tree_summary_orders.column("order_id", width=90, anchor="center")
        self.tree_summary_orders.column("created_at", width=110, anchor="center")
        self.tree_summary_orders.column("username", width=120, anchor="w")
        self.tree_summary_orders.column("subtotal", width=120, anchor="e")
        self.tree_summary_orders.column("vat", width=90, anchor="e")
        self.tree_summary_orders.column("total", width=110, anchor="e")
        self.tree_summary_orders.column("payment_ref", width=120, anchor="center")

        self.tree_summary_orders.pack(fill="both", expand=True, padx=5, pady=5)

        # ========= สรุปยอด =========
        box2 = tk.LabelFrame(wrap, text="สรุปรายได้รวม", bg="#ffffff", font=("Segoe UI", 10, "bold"))
        box2.pack(fill="x", pady=(0, 8))

        self.lbl_sum_orders = tk.Label(box2, text="จำนวนออเดอร์: 0", bg="#ffffff", anchor="w")
        self.lbl_sum_orders.pack(fill="x", padx=8, pady=2)

        self.lbl_sum_subtotal = tk.Label(box2, text="ก่อนภาษี (รวม VAT): 0.00", bg="#ffffff", anchor="w")
        self.lbl_sum_subtotal.pack(fill="x", padx=8, pady=2)

        self.lbl_sum_vat = tk.Label(box2, text="ภาษีมูลค่าเพิ่ม (VAT): 0.00", bg="#ffffff", anchor="w")
        self.lbl_sum_vat.pack(fill="x", padx=8, pady=2)

        self.lbl_sum_total = tk.Label(box2, text="รวมทั้งสิ้น: 0.00", bg="#ffffff", anchor="w",
                                    font=("Segoe UI", 10, "bold"))
        self.lbl_sum_total.pack(fill="x", padx=8, pady=2)

        # ========= สินค้าขายดี =========
        box3 = tk.LabelFrame(wrap, text="สินค้าขายดี 5 อันดับ", bg="#ffffff", font=("Segoe UI", 10, "bold"))
        box3.pack(fill="both", expand=True)

        cols2 = ("rank", "name", "qty", "amount")
        self.tree_top5 = ttk.Treeview(box3, columns=cols2, show="headings", height=5)

        self.tree_top5.heading("rank", text="ลำดับ")
        self.tree_top5.heading("name", text="สินค้า")
        self.tree_top5.heading("qty", text="จำนวนที่ขายได้")
        self.tree_top5.heading("amount", text="ยอดขาย (฿)")

        self.tree_top5.column("rank", width=60, anchor="center")
        self.tree_top5.column("name", width=320, anchor="w")
        self.tree_top5.column("qty", width=120, anchor="center")
        self.tree_top5.column("amount", width=140, anchor="e")

        self.tree_top5.pack(fill="both", expand=True, padx=5, pady=5)

        self.load_order_summary()
    
    def load_order_summary(self):
        for i in self.tree_summary_orders.get_children():
            self.tree_summary_orders.delete(i)

        for i in self.tree_top5.get_children():
            self.tree_top5.delete(i)

        mode = self.summary_mode.get()
        d = self.sum_day.get()
        m = self.sum_month.get()
        y = self.sum_year.get()

        where_sql = ""
        params = []

        if mode == "day":
            where_sql = """
                WHERE o.status IN ('created', 'paid', 'approved', 'success')
                AND strftime('%d', o.created_at)=?
                AND strftime('%m', o.created_at)=?
                AND strftime('%Y', o.created_at)=?
            """
            params = [d, m, y]

        elif mode == "month":
            where_sql = """
                WHERE o.status IN ('created', 'paid', 'approved', 'success')
                AND strftime('%m', o.created_at)=?
                AND strftime('%Y', o.created_at)=?
            """
            params = [m, y]

        elif mode == "year":
            where_sql = """
                WHERE o.status IN ('created', 'paid', 'approved', 'success')
                AND strftime('%Y', o.created_at)=?
            """
            params = [y]

        elif mode == "year":
            where_sql = """
                WHERE o.status='success'
                AND strftime('%Y', o.created_at)=?
            """
            params = [y]

        rows = self.app.db(f"""
            SELECT o.id,
                substr(o.created_at, 1, 10) as created_date,
                COALESCE(u.full_name, u.username, '-'),
                IFNULL(o.total, 0),
                IFNULL(o.vat, 0),
                IFNULL(o.grand_total, 0),
                IFNULL(o.payment_ref, '-')
            FROM orders o
            LEFT JOIN users u ON u.id = o.user_id
            {where_sql}
            ORDER BY o.created_at DESC
        """, tuple(params), all=True)

        total_orders = 0
        sum_subtotal = 0.0
        sum_vat = 0.0
        sum_total = 0.0

        for oid, created_at, username, subtotal, vat, total, payment_ref in rows:
            subtotal = float(subtotal or 0)
            vat = float(vat or 0)
            total = float(total or 0)

            # fallback สำหรับข้อมูลเก่าที่ VAT / ยอดรวม ยังเป็น 0
            if subtotal > 0 and vat == 0:
                vat = round(subtotal * 0.07, 2)
            if subtotal > 0 and total == 0:
                total = subtotal + vat

            total_orders += 1
            sum_subtotal += subtotal
            sum_vat += vat
            sum_total += total

            self.tree_summary_orders.insert("", "end", values=(
                oid,
                created_at,
                username,
                f"฿{subtotal:,.2f}",
                f"฿{vat:,.2f}",
                f"฿{total:,.2f}",
                payment_ref
            ))

        self.lbl_sum_orders.config(text=f"จำนวนออเดอร์: {total_orders}")
        self.lbl_sum_subtotal.config(text=f"ก่อนภาษี (รวม VAT): ฿{sum_subtotal:,.2f}")
        self.lbl_sum_vat.config(text=f"ภาษีมูลค่าเพิ่ม (VAT): ฿{sum_vat:,.2f}")
        self.lbl_sum_total.config(text=f"รวมทั้งสิ้น: ฿{sum_total:,.2f}")

        top_rows = self.app.db(f"""
            SELECT IFNULL(p.name, '-'),
                SUM(oi.qty) as total_qty,
                SUM(oi.qty * oi.price) as total_amount
            FROM order_items oi
            JOIN orders o ON o.id = oi.order_id
            LEFT JOIN products p ON p.id = oi.product_id
            {where_sql}
            GROUP BY oi.product_id, p.name
            ORDER BY total_qty DESC, total_amount DESC
            LIMIT 5
        """, tuple(params), all=True)

        rank = 1
        for name, qty, amount in top_rows:
            self.tree_top5.insert("", "end", values=(
                rank,
                name,
                int(qty or 0),
                f"฿{float(amount or 0):,.2f}"
            ))
            rank += 1

    def open_order_detail(self, oid: int):
        """เปิดหน้าต่างแสดงรายละเอียดสินค้าที่อยู่ในคำสั่งซื้อ"""
        # รายการสินค้าในออเดอร์
        rows = self.db("""
            SELECT oi.product_id,
                IFNULL(p.name,''), IFNULL(p.image_path,''),
                oi.qty, oi.price
            FROM order_items oi
            JOIN products p ON p.id = oi.product_id
            WHERE oi.order_id = ?
        """, (oid,), all=True)

        # ดึงยอดจาก orders (มี total / vat / grand_total)
        order_row = self.db("""
            SELECT
                total,
                IFNULL(vat, 0),
                IFNULL(grand_total, 0)
            FROM orders
            WHERE id=?
        """, (oid,), one=True)

        if not rows:
            messagebox.showinfo("รายละเอียดคำสั่งซื้อ", "ไม่พบรายการสินค้าในคำสั่งซื้อนี้")
            return

        win = tk.Toplevel(self)
        win.title(f"รายละเอียดคำสั่งซื้อ #{oid}")
        win.configure(bg="#ffffff")
        win.geometry("520x480")

        # หัว
        head = tk.Frame(win, bg="#ffffff")
        head.pack(fill="x", padx=16, pady=(10, 6))
        tk.Label(
            head,
            text=f"คำสั่งซื้อ #{oid}",
            bg="#ffffff", fg="#111111",
            font=("Segoe UI", 14, "bold")
        ).pack(anchor="w")

        body = tk.Frame(win, bg="#ffffff")
        body.pack(fill="both", expand=True, padx=12, pady=4)

        # แสดงรายการ + นับ total (ก่อน VAT)
        total = 0.0
        for pid, name, img_path, qty, price in rows:
            line_total = float(price) * int(qty)
            total += line_total

            rowf = tk.Frame(body, bg="#ffffff")
            rowf.pack(fill="x", pady=6)

            # รูปสินค้าเล็ก
            img_box = tk.Frame(rowf, width=72, height=72, bg="#f5f5f5")
            img_box.pack_propagate(False)
            img_box.pack(side="left")

            if img_path and os.path.exists(img_path):
                im = load_image_cover(img_path, 72, 72)
                if im:
                    lbl_img = tk.Label(img_box, image=im, bg="#f5f5f5")
                    lbl_img.image = im
                    lbl_img.pack(fill="both", expand=True)
            else:
                tk.Label(img_box, text="", bg="#f5f5f5").pack(fill="both", expand=True)

            # ข้อมูลสินค้า
            info = tk.Frame(rowf, bg="#ffffff")
            info.pack(side="left", fill="x", expand=True, padx=8)

            tk.Label(
                info,
                text=name,
                bg="#ffffff", fg="#111111",
                font=("Segoe UI", 11),
                wraplength=320, justify="left", anchor="w"
            ).pack(anchor="w")

            tk.Label(
                info,
                text=f"x{qty}",
                bg="#ffffff", fg="#9ca3af",
                font=("Segoe UI", 10)
            ).pack(anchor="w")

            # ราคารวมต่อรายการ
            tk.Label(
                rowf,
                text=f"฿{line_total:,.2f}",
                bg="#ffffff", fg="#111111",
                font=("Segoe UI", 11, "bold")
            ).pack(side="right", padx=4)

        # ===== คำนวณยอดก่อน VAT / VAT / รวม VAT =====
        if order_row:
            db_total, db_vat, db_grand = order_row
            if db_grand:  # ถ้าใน DB มี grand_total แล้ว ใช้อันนั้น
                total_before_vat = float(db_total)
                vat = float(db_vat) if db_vat else round(total_before_vat * 0.07, 2)
                grand_total = float(db_grand)
            else:
                total_before_vat = total
                vat = round(total_before_vat * 0.07, 2)
                grand_total = total_before_vat + vat
        else:
            total_before_vat = total
            vat = round(total_before_vat * 0.07, 2)
            grand_total = total_before_vat + vat

        # เส้นคั่นก่อนสรุป
        tk.Frame(win, bg="#f0f0f0", height=1).pack(fill="x", padx=12, pady=(4,4))

        foot = tk.Frame(win, bg="#ffffff")
        foot.pack(fill="x", padx=16, pady=(0, 12))

        # แถว 1: รวมก่อน VAT
        row1 = tk.Frame(foot, bg="#ffffff"); row1.pack(fill="x")
        tk.Label(
            row1,
            text="รวมคำสั่งซื้อ (ก่อน VAT)",
            bg="#ffffff", fg="#111111",
            font=("Segoe UI", 11)
        ).pack(side="left")
        tk.Label(
            row1,
            text=f"฿{total_before_vat:,.2f}",
            bg="#ffffff", fg="#111111",
            font=("Segoe UI", 11)
        ).pack(side="right")

        # แถว 2: VAT 7%
        row2 = tk.Frame(foot, bg="#ffffff"); row2.pack(fill="x")
        tk.Label(
            row2,
            text="ภาษีมูลค่าเพิ่ม (7%)",
            bg="#ffffff", fg="#111111",
            font=("Segoe UI", 11)
        ).pack(side="left")
        tk.Label(
            row2,
            text=f"฿{vat:,.2f}",
            bg="#ffffff", fg="#111111",
            font=("Segoe UI", 11)
        ).pack(side="right")

        # แถว 3: รวมทั้งสิ้น (รวม VAT)
        row3 = tk.Frame(foot, bg="#ffffff"); row3.pack(fill="x", pady=(4, 0))
        tk.Label(
            row3,
            text="รวมทั้งสิ้น (รวม VAT)",
            bg="#ffffff", fg="#111111",
            font=("Segoe UI", 12, "bold")
        ).pack(side="left")
        tk.Label(
            row3,
            text=f"฿{grand_total:,.2f}",
            bg="#ffffff", fg="#e53935",
            font=("Segoe UI", 14, "bold")
        ).pack(side="right")

    def _choose_img(self):
        path = filedialog.askopenfilename(
            title="เลือกไฟล์รูปสินค้า",
            filetypes=[("Images", "*.png;*.jpg;*.jpeg"), ("All files", "*.*")]
        )
        if path:
            self.f_img.delete(0, END)
            self.f_img.insert(0, path)
    def _choose_single_extra(self, idx):
        path = filedialog.askopenfilename(
            parent=self,
            title=f"เลือกรูปเพิ่มเติม ตำแหน่ง {idx+1}",
            filetypes=[
                ("Images", ("*.png","*.jpg","*.jpeg","*.webp","*.jfif")),
                ("All files", "*.*"),
            ]
        )
        if not path:
            return

        self.extra_imgs[idx] = path
        name = os.path.basename(path)
        self.extra_labels[idx].config(text=name)

    def _wipe_existing_extras(self):
        main = self.f_img.get().strip()
        if not main:
            messagebox.showinfo("ลบรูปเพิ่มเติม","กรุณาเลือก/กรอก image_path หลักก่อน")
            return
        base, ext = os.path.splitext(main)
        n = 0
        for i in range(1, 5):
            # รองรับทั้งสกุลเดิมและ .png/.jpg/.jpeg
            for ex in [ext, ".png", ".jpg", ".jpeg"]:
                p = f"{base}_{i}{ex}"
                if os.path.exists(p):
                    try:
                        os.remove(p); n += 1
                    except:
                        pass
        messagebox.showinfo("ลบรูปเพิ่มเติม", f"ลบไฟล์เพิ่มเติมเดิม {n} ไฟล์แล้ว")
        self.extra_imgs = [None, None, None, None]
        if hasattr(self, "f_extra_hint"):
            self.f_extra_hint.config(text="(ยังไม่เลือก)")

    def open_form(self, edit=False):
        """โหลดค่าจาก selection ไปยังฟอร์ม หรือเคลียร์เพื่อเพิ่มใหม่"""
        if not edit:
            self.clear_form()
            return

        tr, vals = self._get_selected()
        if not vals:
            messagebox.showinfo("แก้ไข", "กรุณาเลือกแถวในตารางก่อน"); return

        # ค่าเรียงตามคอลัมน์ใน tree
        (pid, name, brand, cat, price, stock, is_del, is_feat, desc, img, disc) = vals
        self.clear_form()          # ← ให้ล้างก่อน
        self.editing_id = int(pid) # ← แล้วค่อยตั้ง editing_id
        # เคลียร์รูปเพิ่มเติมที่กำลังเลือกใหม่ทุกครั้ง
        self.extra_imgs = [None, None, None, None]
        for lbl in getattr(self, "extra_labels", []):
            lbl.config(text="(ยังไม่เลือก)")
        if hasattr(self, "f_extra_hint"):
            self.f_extra_hint.config(text="(ยังไม่เลือก)")


# … แล้วใส่ค่าลงฟอร์มเหมือนเดิม
        self.f_name.insert(0, name)
        self.f_brand.insert(0, brand)
        self.f_cat.set(cat)
        self.f_price.insert(0, str(price))
        self.f_stock.insert(0, str(stock))
        if str(disc).strip():
            self.f_disc.insert(0, str(disc))
        self.f_img.insert(0, img)
        self.f_desc.insert("1.0", desc)
        # อัปเดต label ของรูปเพิ่มเติมตามไฟล์ที่มีอยู่จริง (base_1..base_4)
        try:
            for i, lbl in enumerate(self.extra_labels):
                lbl.config(text="(ยังไม่เลือก)")
            self.extra_imgs = [None, None, None, None]
            if img:
                from glob import glob
                base, ext = os.path.splitext(img)
                for i in range(1, 5):
                    found = []
                    for ex in [ext, ".png", ".jpg", ".jpeg"]:
                        found += glob(f"{base}_{i}{ex}")
                    if found:
                        self.extra_imgs[i-1] = found[0]
                        self.extra_labels[i-1].config(text=os.path.basename(found[0]))
        except Exception:
            pass

    def save(self):
        name  = self.f_name.get().strip()
        brand = self.f_brand.get().strip()
        cat   = self.f_cat.get().strip()
        price = self.f_price.get().strip()
        stock = self.f_stock.get().strip()
        disc  = self.f_disc.get().strip()
        desc  = self.f_desc.get("1.0", "end-1c").strip()
        src_img = self.f_img.get().strip() or None

        if not name or not price or not stock:
            messagebox.showerror("ข้อผิดพลาด", "กรุณากรอก ชื่อสินค้า/ราคา/สต็อก"); return
        try:
            price = float(price); stock = int(stock)
            dval  = None if not disc.strip() else float(disc)
        except:
            messagebox.showerror("ข้อผิดพลาด", "ราคา/สต็อก/ลดเหลือ ต้องเป็นตัวเลข"); return

        # --- รูปหลัก -> บังคับอยู่ใน images/ เสมอ ---
        final_img = None
        if src_img:
            try:
                import shutil
                os.makedirs("images", exist_ok=True)
                filename = os.path.basename(src_img)
                dest = os.path.join("images", filename)
                if os.path.abspath(os.path.dirname(src_img)) != os.path.abspath("images"):
                    base, ext = os.path.splitext(filename)
                    i, cand = 1, dest
                    while os.path.exists(cand) and os.path.abspath(src_img) != os.path.abspath(cand):
                        cand = os.path.join("images", f"{base}_{i}{ext}"); i += 1
                    shutil.copy(src_img, cand); final_img = cand
                else:
                    final_img = src_img
            except:
                final_img = src_img
        else:
            if self.editing_id:
                row = self.app.db("SELECT IFNULL(image_path,'') FROM products WHERE id=?",
                                (self.editing_id,), one=True)
                final_img = (row[0] or None) if row else None

        # --- รูปเพิ่มเติม (_1.._4) ข้าง ๆ final_img ---
        if final_img:
            try:
                import shutil
                base, ext = os.path.splitext(final_img)
                # ลบเก่า (หลายสกุล)
                for i in range(1, 5):
                    for e in [".jpg",".jpeg",".png",".webp",".jfif",".JPG",".JPEG",".PNG",".WEBP",".JFIF"]:
                        p = f"{base}_{i}{e}"
                        if os.path.exists(p):
                            try: os.remove(p)
                            except: pass
                # คัดลอกใหม่ตามที่เลือก
                for i, src in enumerate(self.extra_imgs, start=1):
                    if not src or i > 4: continue
                    _, s_ext = os.path.splitext(src)
                    use_ext = s_ext if s_ext else (ext if ext else ".jpg")
                    shutil.copy(src, f"{base}_{i}{use_ext}")
            except Exception as e:
                print("extra images error:", e)

        # --- เขียน DB ---
        conn = get_conn(); c = conn.cursor()
        if self.editing_id:
            c.execute("""
                UPDATE products 
                SET name=?, brand=?, category=?, price=?, stock=?, description=?,
                    image_path=?, discount_price=?
                WHERE id=?
            """, (name, brand or None, cat or None, price, stock, desc, final_img, dval, self.editing_id))
            messagebox.showinfo("สำเร็จ", "แก้ไขข้อมูลสินค้าเรียบร้อยแล้ว")
        else:
            c.execute("""
                INSERT INTO products(name, brand, category, price, stock, description, image_path, discount_price)
                VALUES (?,?,?,?,?,?,?,?)
            """, (name, brand or None, cat or None, price, stock, desc, final_img, dval))
            messagebox.showinfo("สำเร็จ", "เพิ่มสินค้าเรียบร้อยแล้ว")
        conn.commit(); conn.close()

        self.extra_imgs = [None, None, None, None]
        for lbl in getattr(self, "extra_labels", []): lbl.config(text="(ยังไม่เลือก)")
        if hasattr(self, "f_extra_hint"): self.f_extra_hint.config(text="(ยังไม่เลือก)")
        self.refresh(); self.clear_form(); self.editing_id = None

    def set_featured(self, flag: bool):
        tr, vals = self._get_selected()
        if not vals:
            messagebox.showinfo("แนะนำ", "กรุณาเลือกสินค้า"); return
        pid = int(vals[0])
        self.app.db("UPDATE products SET is_featured=? WHERE id=?", (1 if flag else 0, pid), commit=True)
        self.refresh()

    def set_discount(self):
        tr, vals = self._get_selected()
        if not vals:
            messagebox.showinfo("ลดราคา", "กรุณาเลือกสินค้า"); return
        pid, name, *_ = vals
        pid = int(pid)
        # ใช้ simpledialog ขอราคาลด
        val = simpledialog.askstring("ตั้งลดราคา", f"{name}\nใส่ราคาหลังลด (เว้นว่างเพื่อยกเลิก)")
        if val is None:
            return
        val = val.strip()
        if not val:
            return
        try:
            d = float(val)
        except:
            messagebox.showerror("ลดราคา", "รูปแบบตัวเลขไม่ถูกต้อง"); return
        price = self.app.db("SELECT price FROM products WHERE id=?", (pid,), one=True)[0]
        if d >= price:
            messagebox.showerror("ลดราคา", "ราคาหลังลดต้องน้อยกว่าราคาปกติ"); return
        self.app.db("UPDATE products SET discount_price=? WHERE id=?", (d, pid), commit=True)
        self.refresh()

    def clear_discount(self):
        tr, vals = self._get_selected()
        if not vals:
            messagebox.showinfo("ยกเลิกลด", "กรุณาเลือกสินค้า"); return
        pid = int(vals[0])
        self.app.db("UPDATE products SET discount_price=NULL WHERE id=?", (pid,), commit=True)
        self.refresh()

    def toggle_delete(self):
        tr, vals = self._get_selected()
        if not vals:
            messagebox.showinfo("ลบ/กู้คืน", "กรุณาเลือกสินค้า"); return
        pid = int(vals[0])
        is_del = int(vals[6])
        newv = 0 if is_del else 1
        self.app.db("UPDATE products SET is_deleted=? WHERE id=?", (newv, pid), commit=True)
        self.refresh()

    # ============ ตรวจสลิป ============
    def verify(self, approve: bool):
        sel = self.tree_pay.focus()
        if not sel:
            messagebox.showinfo("ตรวจสลิป", "กรุณาเลือกสลิป")
            return

        pay_id, oid, slip, status, uploaded = self.tree_pay.item(sel, "values")

        try:
            oid = int(oid)
        except:
            messagebox.showerror("ตรวจสลิป", "เลข Order ไม่ถูกต้อง")
            return

        new_status = "approved" if approve else "rejected"

        # อัปเดตสถานะในตาราง payments
        self.app.db(
            "UPDATE payments SET verify_status=? WHERE id=?",
            (new_status, pay_id),
            commit=True
        )

        if approve:
            # ✅ อนุมัติ: เปลี่ยน order เป็น paid (ไม่คืนสต๊อก)
            self.app.db(
                "UPDATE orders SET status='paid' WHERE id=?",
                (oid,),
                commit=True
            )
        else:
            # ❌ ไม่อนุมัติ: คืนสต๊อก แล้วเซ็ตเป็น rejected
            self.app.restore_stock_for_order(oid)
            self.app.db(
                "UPDATE orders SET status='rejected' WHERE id=?",
                (oid,),
                commit=True
            )

        self.refresh()
def valid_username(username):
    username = username.strip()
    return re.fullmatch(r"[A-Za-z0-9_]{8,}", username) is not None


def valid_password(password):
    if len(password) < 8:
        return False
    # ห้ามมีอักษรไทย
    return re.search(r"[\u0E00-\u0E7F]", password) is None
# ---------- แอปหลัก ----------
class App(Tk):
    def __init__(self):
        super().__init__()
        self.title("Elite Petanque SHOP – Tkinter + SQLite")
        self.image_cache = {}
        # --- ทำให้เปิดมาเต็มจอ ---
        try:
            self.state("zoomed")  # Windows เต็มจอแต่ไม่บัง Taskbar
        except Exception:
            self.attributes("-fullscreen", True)  # สำหรับ macOS / Linux
        # --- ปุ่มลัดสำหรับสลับ fullscreen ---
        self.bind("<F11>", self._toggle_fullscreen)
        self.bind("<Escape>", self._exit_fullscreen)
        init_db()
        self.current_user = None

        style = ttk.Style(self)
        try: style.theme_use("vista")
        except: pass
        style.configure("TButton", padding=6)

        # Header
        header = Frame(self, bg="#111111"); header.pack(fill="x")
        inner = Frame(header, bg="#111111"); inner.pack(fill="x", padx=14, pady=10)

        # โลโก้ + ชื่อร้าน
        lg = load_image_or_none(LOGO_PATH)
        if lg: Label(inner, image=lg, bg="#111111").pack(side="left", padx=(0,10)); self._lg = lg
        else: Label(inner, text=".", fg="#ffffff", bg="#111111").pack(side="left", padx=(0,10))
        Label(inner, text="Elite Petanque SHOP", fg="#ffffff", bg="#111111",
              font=("Segoe UI", 18, "bold")).pack(side="left", padx=(0,20))

        # ค้นหา + ตะกร้า
        s_wrap = Frame(inner, bg="#111111"); s_wrap.pack(side="left", expand=True)
        s_box = Frame(s_wrap, bg="#222222", highlightbackground="#333333", highlightthickness=1)
        s_box.pack(side="left", padx=6)
        s_icon = load_image_or_none(SEARCH_ICON_PATH)
        if s_icon: Label(s_box, image=s_icon, bg="#222222").pack(side="left", padx=(8,6), pady=4); self._si = s_icon
        else: Label(s_box, text="[]]", fg="#bbbbbb", bg="#222222").pack(side="left", padx=(8,6), pady=4)
        self.search_entry = Entry(
            s_box, relief="flat", bg="#222222",
            fg="#888888", insertbackground="#ffffff",
            width=36
        )
        self.search_entry.pack(side="left", padx=(0,8), pady=6, ipady=2)
        self.search_entry.bind("<Return>", lambda e: self.do_search())

        placeholder = "ค้นหา"
        self.search_entry.insert(0, placeholder)

        def on_focus_in(e):
            if self.search_entry.get() == placeholder:
                self.search_entry.delete(0, END)
                self.search_entry.config(fg="#ffffff")

        def on_focus_out(e):
            if not self.search_entry.get().strip():
                self.search_entry.insert(0, placeholder)
                self.search_entry.config(fg="#888888")

        self.search_entry.bind("<FocusIn>", on_focus_in)
        self.search_entry.bind("<FocusOut>", on_focus_out)

        Button(s_wrap, text="ค้นหา", bg=ACCENT, fg="#000", activebackground="#f7da55", relief="flat",
               command=self.do_search).pack(side="left", padx=(6,8))

        self.cart_count = IntVar(value=0)
        self.btn_cart = Button(s_wrap, text="ตะกร้า (0)", bg="#2b2b2b", fg="#ffffff",
                       activebackground="#333333", relief="flat",
                       command=self.show_cart)
        
        self.btn_cart.pack(side="left")

        # เมนูด้านขวา
        nav = Frame(inner, bg="#111111"); nav.pack(side="right")
        self.navbar = nav  

        self.btn_home = Button(nav, text="หน้าหลัก", bg="#111111", fg="#ffffff",
                            activebackground="#222222", relief="flat",
                            padx=10, pady=6, command=self.show_home, cursor="hand2")
        self.btn_home.pack(side="left", padx=(6,0))
        self._apply_nav_hover(self.btn_home)  # << เพิ่มไฮไลท์เหมือนเมนู

        mb = Menubutton(
            nav, text="สินค้าทั้งหมด ⌄",
            bg="#111111", fg="#ffffff",
            relief="flat",
            padx=10, pady=6, cursor="hand2",
            highlightthickness=0, activebackground="#222222", activeforeground="#ffffff"
        )
        mb.pack(side="left", padx=(6,0))
        # ปุ่มการสั่งซื้อของฉัน
        self.btn_my_orders = Button(
            nav, text="การสั่งซื้อของฉัน",
            bg="#111111", fg="#ffffff",
            activebackground="#222222",
            relief="flat", padx=10, pady=6,
            command=self.show_my_orders
        )
        self.btn_my_orders.pack_forget()  # ⬅️ ซ่อนก่อนจนกว่าจะล็อกอิน
        # ใช้ hover helper เดียวกับปุ่มอื่น
        self._apply_nav_hover(mb, base="#111111", hover="#222222")

        # เมนูหลัก/เมนูย่อย ใช้ตัวช่วย make_styled_menu
        menu = make_styled_menu(mb)
        sub_boules = make_styled_menu(menu)

        for br in ["Obut", "Marathon", "GRAND SPORT", "La Franc"]:
            sub_boules.add_command(
                label=br,
                command=lambda b=br: self.show_products(category="ลูกเปตอง", brand=b)
            )

        menu.add_cascade(label="ลูกเปตอง", menu=sub_boules)
        menu.add_command(label="ลูกแก่น", command=lambda: self.show_products(category="ลูกแก่น"))
        menu.add_command(label="อุปกรณ์วัดระยะ", command=lambda: self.show_products(category="อุปกรณ์วัดระยะ"))
        menu.add_command(label="อุปกรณ์เสริมอื่นๆ", command=lambda: self.show_products(category="อุปกรณ์เสริมอื่นๆ"))

        mb.configure(menu=menu)

        self.btn_login = Button(nav, text="เข้าสู่ระบบ", bg="#111111", fg="#ffffff",
                                activebackground="#222222", relief="flat", padx=10, pady=6,
                                command=self.show_login, cursor="hand2")
        self.btn_login.pack(side="left", padx=(6,0))
        self._apply_nav_hover(self.btn_login)

        self.btn_register = Button(nav, text="สมัครสมาชิก", bg="#111111", fg="#ffffff",
                                activebackground="#222222", relief="flat", padx=10, pady=6,
                                command=self.show_register, cursor="hand2")
        self.btn_register.pack(side="left", padx=(6,0))
        self._apply_nav_hover(self.btn_register)
        # สร้างช่องทักทายผู้ใช้ (เริ่มต้นซ่อนไว้)
        self.lbl_greeting = Label(nav, text="", bg="#111111", fg="#ffffff",
                                font=("Segoe UI", 11, "bold"))
        self.lbl_greeting.pack_forget()
        self.btn_admin = Button(nav, text="แก้ไขข้อมูลสินค้า", bg="#111111", fg="#ffffff",
                        activebackground="#222222", relief="flat",
                        padx=10, pady=6, command=self.show_admin)

        self.btn_profile = Button(nav, text="โปรไฟล์", bg="#111111", fg="#ffffff",
                          relief="flat", padx=10, pady=6,
                          command=self.show_profile)
        self.btn_profile.pack_forget()  # ซ่อนไว้ก่อน
        self.bind("<Control-p>", lambda e: self.show_profile())  

        self.btn_logout = Button(nav, text="ออกจากระบบ", bg="#111111", fg="#ffffff",
                         activebackground="#222222", relief="flat",
                         padx=10, pady=6, command=self.do_logout)
        self.btn_logout.pack_forget()  # ซ่อนไว้ก่อน

        # Body
        self.body = Frame(self, bg=BG); self.body.pack(fill="both", expand=True)

        self.page_home = HomePage(self.body, self)
        self.page_products = ProductCardsPage(self.body, self)
        self.page_help = SimplePage(self.body, "ศูนย์ช่วยเหลือ\n(ยังไม่เปิดให้บริการ)")
        self.page_login = LoginSplitPage(self.body, self, side_image_path=LOGIN_IMAGE_PATH)
        self.page_register = RegisterSplitPage(self.body, self, side_image_path=REGISTER_IMAGE_PATH)
        self.page_detail = ProductDetailPage(self.body, self)
        self.page_profile = ProfilePage(self.body, self)
        self.page_admin = AdminPage(self.body, self)   # ← เพิ่มหน้าแอดมินแบบฝัง

        self.show_home()
        self.refresh_cart_badge()
        # หลังสร้าง self.navbar
        self._ensure_auth_buttons()
        self.update_greeting()           # ปุ่มสวัสดี คุณ... ▼
        self.update_admin_visibility()
        self.page_cart = CartPage(self.body, self)
        self.payment_expire_at = None   # เวลาหมดอายุการชำระเงินล่าสุด
        self._timer_job = None          # job ของ after() สำหรับนับถอยหลัง

    def _exit_fullscreen(self, event=None):
        """กด ESC เพื่อออกจาก fullscreen"""
        self.attributes("-fullscreen", False)

    # Utilities
    def db(self, q, params=(), *, one=False, all=False, commit=False):
        conn = get_conn(); cur = conn.cursor(); cur.execute(q, params)
        res=None
        if one: res = cur.fetchone()
        elif all: res = cur.fetchall()
        if commit: conn.commit()
        conn.close(); return res

    def require_login(self):
        if not self.current_user:
            messagebox.showinfo("เข้าสู่ระบบ","กรุณาเข้าสู่ระบบก่อน"); self.show_login(); return False
        return True

    def refresh_cart_badge(self):
        if not self.current_user:
            self.cart_count.set(0); self.btn_cart.config(text="ตะกร้า (0)"); return
        uid = self.current_user["id"]
        total = self.db("SELECT COALESCE(SUM(qty),0) FROM carts WHERE user_id=?", (uid,), one=True)[0]
        self.cart_count.set(total or 0)
        self.btn_cart.config(text=f"ตะกร้า ({self.cart_count.get()})")
    
    def update_greeting(self):
        cu = getattr(self, "current_user", None) or {}
        name = cu.get("username")  # ✅ ใช้ username เท่านั้น
        is_in = bool(name)

        # สร้างปุ่ม “สวัสดี คุณ …” ครั้งแรก
        if not hasattr(self, "greet_btn"):
            from tkinter import Button, Menu
            nb_bg = self.navbar["bg"] if hasattr(self, "navbar") else "#111111"
            self.greet_btn = Button(
                self.navbar, text="", bd=0, bg=nb_bg, activebackground=nb_bg,
                fg="#FFFFFF", activeforeground="#FFFFFF",
                cursor="hand2", relief="flat"
            )
            self._apply_nav_hover(self.greet_btn)  # ✅ มี hover เหมือนปุ่มอื่น
            self.greet_btn.bind("<Button-1>", self._open_account_menu)
            self.account_menu = Menu(self.greet_btn, tearoff=0)

        # อัปเดตข้อความปุ่ม
        if is_in:
            self.greet_btn.config(text=f"สวัสดี คุณ {name}  ▼")
            if not self.greet_btn.winfo_ismapped():
                self.greet_btn.pack(side="left", padx=(12, 0))
        else:
            if self.greet_btn.winfo_ismapped():
                self.greet_btn.pack_forget()

        # แสดงปุ่มการสั่งซื้อของฉันเฉพาะตอนล็อกอินแล้ว
        if hasattr(self, "btn_my_orders"):
            if is_in:
                if not self.btn_my_orders.winfo_ismapped():
                    self.btn_my_orders.pack(side="left", padx=(6, 0))
            else:
                if self.btn_my_orders.winfo_ismapped():
                    self.btn_my_orders.pack_forget()
        # อัปเดตรายการในเมนูทุกครั้ง
        self._build_account_menu()
    
    def start_global_timer(self, duration_secs=3600):
        """เริ่มนับเวลาถอยหลังทั่วแอป (เช่น 1 ชม.)"""
        from datetime import datetime, timedelta
        self.payment_expire_at = datetime.now() + timedelta(seconds=duration_secs)
        if self._timer_job:
            try: self.after_cancel(self._timer_job)
            except: pass
        self._tick_timer()

    def _tick_timer(self):
        """อัปเดตสถานะตัวจับเวลาทุกวินาที (แม้ไม่มีหน้าต่างเปิดอยู่)"""
        from datetime import datetime
        if not self.payment_expire_at:
            self._timer_job = None
            return
        remain = (self.payment_expire_at - datetime.now()).total_seconds()
        if remain > 0:
            self._timer_job = self.after(1000, self._tick_timer)
        else:
            # หมดเวลา → เคลียร์ตัวแปร
            self.payment_expire_at = None
            self._timer_job = None

    def _open_account_menu(self, event=None):
        try:
            x = self.greet_btn.winfo_rootx()
            y = self.greet_btn.winfo_rooty() + self.greet_btn.winfo_height()
            self.account_menu.tk_popup(x, y)
        finally:
            try:
                self.account_menu.grab_release()
            except Exception:
                pass
    def show_contact(self):
        """แสดงหน้าต่าง 'ติดต่อเรา' """

        from tkinter import Toplevel, Label, Frame, Button

        win = Toplevel(self)
        win.title("ติดต่อเรา - Elite Petanque Shop")
        win.configure(bg="#ffffff")
        win.resizable(False, False)

        # จัดตำแหน่งกลางจอ
        w, h = 600, 280
        win.update_idletasks()
        x = (win.winfo_screenwidth() - w) // 2
        y = (win.winfo_screenheight() - h) // 2
        win.geometry(f"{w}x{h}+{x}+{y}")

        # หัวข้อ
        Label(
            win,
            text="ติดต่อเรา",
            font=("Segoe UI", 18, "bold"),
            bg="#ffffff",
            anchor="w"
        ).pack(fill="x", padx=24, pady=(18, 4))

        # เส้นคั่น
        Frame(win, bg="#d9d9d9", height=1).pack(fill="x", padx=24, pady=(0, 16))

        # ข้อความรายละเอียด
        info = (
            "Facebook: setthawut dew\n"
            "Line ID: 0948346755\n"
            "Email: setthawut.kl@gmail.com\n"
            "เบอร์ติดต่อ: 0954693042\n"
            "ที่อยู่: 170/4 ซอย นวลหง 2 ตำบลบ้านเป็ด "
            "อำเภอเมืองขอนแก่น จังหวัดขอนแก่น 40000"
        )

        Label(
            win,
            text=info,
            font=("Segoe UI", 11),
            bg="#ffffff",
            justify="left",
            anchor="nw"
        ).pack(fill="x", padx=24, pady=(0, 16))

        # ปุ่มปิด
        Button(
            win,
            text="ปิด",
            command=win.destroy,
            padx=14,
            pady=4
        ).pack(pady=(0, 16))
    def _build_account_menu(self):
        """เมนูบัญชี: รายการอื่นไฮไลต์ได้ปกติ ยกเว้น 'บัญชี' ไม่ไฮไลต์"""
        import tkinter.font as tkFont

        self.account_menu.delete(0, "end")

        cu = getattr(self, "current_user", None) or {}
        if not cu:
            return
        is_admin = (cu.get("role") == "admin") or (cu.get("username") == "dew")

        # โทนสีให้เหมือนเมนูหลัก
        MENU_BG   = "#f2f2f2"   # พื้นหลังเมนู
        HOVER_BG  = "#d9d9d9"   # พื้นหลังตอน hover (เฉพาะเมนูย่อย)
        TEXT_BLACK = "#000000"  # ดำ
        TEXT_GRAY  = "#4f4f4f"  # เทา (เมนูย่อย)
        FONT = tkFont.Font(family="Segoe UI", size=10)

        # ตั้งค่าเริ่ม: เมนูย่อยมีไฮไลต์ปกติ
        self.account_menu.configure(
            tearoff=0,
            background=MENU_BG,
            foreground=TEXT_GRAY,
            activebackground=HOVER_BG,
            activeforeground=TEXT_BLACK,
            disabledforeground=TEXT_BLACK,  # ให้หัวข้อ 'บัญชี' เป็นดำ
            font=FONT
        )

        # --- หัวข้อ (ไม่ต้องไฮไลต์) ---
        self.account_menu.add_command(label="บัญชี", state="disabled")
        # หา index ของรายการ "บัญชี" แล้วปิดไฮไลต์แค่ตัวนี้
        end = self.account_menu.index("end")
        header_idx = None
        for i in range(end + 1):
            if self.account_menu.entrycget(i, "label") == "บัญชี":
                header_idx = i
                break
        if header_idx is not None:
            # สีตัวอักษรดำ + พื้นหลังคงเดิมทั้งปกติและ active (ตัดไฮไลต์)
            self.account_menu.entryconfig(header_idx,
                foreground=TEXT_BLACK,
                background=MENU_BG,
                activeforeground=TEXT_BLACK,
                activebackground=MENU_BG
            )

        # --- เมนูย่อย (มีไฮไลต์ตามปกติ) ---
        self.account_menu.add_command(label="โปรไฟล์", command=self.show_profile)
        self.account_menu.add_command(label="ติดต่อเรา", command=self.show_contact)
        if is_admin:
            self.account_menu.add_command(label="แก้ไขรายละเอียดสินค้า", command=self.show_admin)
        self.account_menu.add_separator()
        self.account_menu.add_command(label="ออกจากระบบ", command=self.do_logout)
        
        # บังคับสีตัวอักษรเทาให้เมนูย่อย (ยกเว้นหัวข้อ)
        end = self.account_menu.index("end")
        for i in range(end + 1):
            try:
                if i != header_idx and self.account_menu.type(i) != "separator":
                    self.account_menu.entryconfig(i, foreground=TEXT_GRAY)
            except Exception:
                pass

    def _apply_nav_hover(self, widget, base="#111111", hover="#222222"):
        try:
            widget.configure(bg=base, activebackground=hover)
        except Exception:
            pass

        def _on(e): 
            try: widget.configure(bg=hover)
            except: pass
        def _off(e): 
            try: widget.configure(bg=base)
            except: pass

        widget.bind("<Enter>", _on)
        widget.bind("<Leave>", _off)
    
    def show_product_detail(self, product_id):
        row = self.db("""SELECT id,name,IFNULL(brand,''),IFNULL(category,''),price,stock,
                         IFNULL(description,''),IFNULL(image_path,''),discount_price
                         FROM products WHERE id=?""", (product_id,), one=True)
        if row:
            self.page_detail.load_product(row)
            self.raise_page(self.page_detail)
    def _toggle_fullscreen(self, event=None):
        """กด F11 เพื่อสลับ fullscreen"""
        try:
            is_full = bool(self.attributes("-fullscreen"))
        except Exception:
            is_full = False
        self.attributes("-fullscreen", not is_full)

    def update_admin_visibility(self):
        cu = getattr(self, "current_user", None) or {}
        is_in = bool(cu)

        # --- ซ่อนปุ่มเก่า (โปรไฟล์/ออกจากระบบ/แอดมิน) เพราะย้ายไปอยู่ในเมนู "สวัสดี คุณ ..." แล้ว ---
        for name in ("btn_profile", "btn_logout", "btn_admin"):
            if hasattr(self, name):
                try:
                    self.winfo_exists()  # แค่กันกรณีพัง
                    getattr(self, name).pack_forget()
                except:
                    pass

        # --- ปุ่มการสั่งซื้อของฉัน: แสดงเฉพาะตอนล็อกอิน ---
        if hasattr(self, "btn_my_orders"):
            if is_in:
                if not self.btn_my_orders.winfo_ismapped():
                    self.btn_my_orders.pack(side="left", padx=(6, 0))
            else:
                if self.btn_my_orders.winfo_ismapped():
                    self.btn_my_orders.pack_forget()

        # --- ปุ่ม Login / Register: แสดงเฉพาะตอนยังไม่ล็อกอิน ---
        if is_in:
            if hasattr(self, "btn_login") and self.btn_login.winfo_ismapped():
                self.btn_login.pack_forget()
            if hasattr(self, "btn_register") and self.btn_register.winfo_ismapped():
                self.btn_register.pack_forget()
        else:
            if hasattr(self, "btn_login") and not self.btn_login.winfo_ismapped():
                self.btn_login.pack(side="left", padx=(6, 0))
            if hasattr(self, "btn_register") and not self.btn_register.winfo_ismapped():
                self.btn_register.pack(side="left", padx=(6, 0))

        # --- อัปเดตปุ่ม "สวัสดี คุณ ... ▼" ให้ถูกกับสถานะล็อกอิน ---
        self.update_greeting()
    
    def _ensure_auth_buttons(self):
        nb_bg = self.navbar["bg"] if hasattr(self, "navbar") else "#111111"
        def _mk(name, text, cmd):
            if not hasattr(self, name) or getattr(self, name) is None:
                from tkinter import Button
                btn = Button(self.navbar, text=text, command=cmd,
                            bd=0, bg=nb_bg, activebackground="#222222",
                            fg="#FFFFFF", activeforeground="#FFFFFF",
                            cursor="hand2", relief="flat")
                setattr(self, name, btn)
                # << เพิ่มไฮไลท์ให้ปุ่มที่เพิ่งสร้าง
                try:
                    self._apply_nav_hover(btn, base=nb_bg, hover="#222222")
                except Exception:
                    pass
        _mk("btn_login",    "เข้าสู่ระบบ",  getattr(self, "show_login",    lambda: None))
        _mk("btn_register", "สมัครสมาชิก",  getattr(self, "show_register", lambda: None))

    def restore_stock_for_order(self, oid):
        """
        คืนสต๊อกจาก order_items ของออเดอร์นี้กลับเข้า products
        ใช้ตอนออเดอร์โดน reject / cancel / expired
        """

        # เช็คสถานะก่อน
        row = self.db(
            "SELECT status FROM orders WHERE id=?",
            (oid,),
            one=True
        )

        if not row:
            return

        status = (row[0] or "").lower()

        # ถ้าจ่ายเงินแล้ว ไม่คืนสต๊อก
        if status == "paid":
            return

        items = self.db(
            "SELECT product_id, qty FROM order_items WHERE order_id=?",
            (oid,),
            all=True
        )

        if not items:
            return

        conn = get_conn()
        cur = conn.cursor()

        try:
            for pid, qty in items:
                qty = int(qty or 0)

                cur.execute(
                    "UPDATE products SET stock = stock + ? WHERE id=?",
                    (qty, pid)
                )

            conn.commit()

        except Exception as e:
            conn.rollback()
            print("restore_stock_for_order error:", e)

        finally:
            conn.close()

    def raise_page(self, page):
        for w in self.body.winfo_children(): w.pack_forget()
        page.pack(fill="both", expand=True)

    def show_home(self): self.raise_page(self.page_home)
    def show_help(self): self.raise_page(self.page_help)
    def show_login(self): self.raise_page(self.page_login)
    def show_register(self): self.raise_page(self.page_register)

    def show_admin(self):
        self.raise_page(self.page_admin)

    def show_products(self, category=None, brand=None, q=None):
        self.page_products.current_filter = {"category": category, "brand": brand, "q": q}
        self.raise_page(self.page_products)

    # Actions
    def do_search(self):
        q = self.search_entry.get().strip()
        if not q or q == "ค้นหา":
            messagebox.showinfo("ค้นหา", "กรุณาพิมพ์คำค้นหา")
            return
        self.show_products(q=q)

    def open_cart_window(self):
        if not self.require_login(): return
        CartWindow.open(self)

    def open_payment_window(self):
        if not self.require_login(): 
            return
        PaymentWindow.open(self)   # เปิดหน้าต่างใหม่

    def show_profile(self):
        if not self.require_login():
            return

        # --- เปิดหน้าต่างใหม่ (Toplevel) ---
        win = Toplevel(self)
        win.title("โปรไฟล์ผู้ใช้")
        win.configure(bg=BG)            # ใช้ BG เดิม เพื่อให้โทนสีเหมือนหน้าเดิม
        win.resizable(False, False)

        # กลางจอ ขนาดพอดีกับการ์ดเดิมของ ProfilePage
        W, H = 460, 600   
        x = (win.winfo_screenwidth() // 2) - (W // 2)
        y = (win.winfo_screenheight() // 2) - (H // 2)
        win.geometry(f"{W}x{H}+{x}+{y}")

        # Modal (ล็อกโฟกัสไว้ที่หน้าต่างโปรไฟล์)
        try:
            win.transient(self.winfo_toplevel())
            win.grab_set()
            win.focus_set()
        except:
            pass

        # --- ใช้ ProfilePage "ตัวเดิม" หน้าตาเดิมทุกอย่าง ---
        page = ProfilePage(win, self)   # parent=win (แทน self.body)
        page.pack(fill="both", expand=True)
        page.editing = False
        page.render()
    
    def do_logout(self):
        if not self.current_user:
            return
        if messagebox.askyesno("ออกจากระบบ", "คุณต้องการออกจากระบบหรือไม่?"):
            self.current_user = None
            self.update_admin_visibility()
            self.refresh_cart_badge()
            self.update_greeting()
            self.show_home()
            messagebox.showinfo("ออกจากระบบ", "ออกจากระบบสำเร็จ")
    def show_cart(self):
        if not self.require_login():
            return
        self.page_cart.refresh()
        self.raise_page(self.page_cart)
    def show_my_orders(self):
        if not self.require_login():
            return

        uid = self.current_user["id"]

        win = Toplevel(self)
        win.title("การสั่งซื้อของฉัน")
        win.geometry("800x500")
        win.configure(bg="#ffffff")

        import tkinter as tk
        from tkinter import ttk

        # ---------- หัวเรื่อง ----------
        tk.Label(
            win,
            text="การสั่งซื้อของฉัน",
            bg="#ffffff",
            fg="#111111",
            font=("Segoe UI", 16, "bold")
        ).pack(anchor="w", padx=16, pady=(12, 4))

        # ---------- ปุ่มแท็บ ----------
        tab_bar = tk.Frame(win, bg="#ffffff")
        tab_bar.pack(fill="x", padx=16, pady=(0, 8))

        current_tab = tk.StringVar(value="wait")

        def set_tab(name):
            current_tab.set(name)
            render_orders()

        def make_tab_button(text, key):
            btn = tk.Button(
                tab_bar,
                text=text,
                bd=0,
                padx=18, pady=6,
                font=("Segoe UI", 11, "bold"),
                cursor="hand2",
                command=lambda k=key: set_tab(k)
            )
            btn._key = key
            btn.pack(side="left", padx=(0, 8))
            return btn

        btn_wait       = make_tab_button("ที่ต้องชำระ", "wait")
        btn_processing = make_tab_button("รอทำรายการ", "processing")
        btn_succ       = make_tab_button("สำเร็จ", "success")
        btn_cancel     = make_tab_button("ยกเลิกแล้ว", "cancel")

        # ---------- พื้นที่เลื่อน ----------
        container = tk.Frame(win, bg="#ffffff")
        container.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        canvas = tk.Canvas(container, bg="#ffffff", highlightthickness=0)
        scroll = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scroll.set)

        scroll.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        list_frame = tk.Frame(canvas, bg="#ffffff")
        canvas.create_window((0, 0), window=list_frame, anchor="nw")

        def _on_config(event):
            canvas.configure(scrollregion=canvas.bbox("all"))

        list_frame.bind("<Configure>", _on_config)

        def status_to_tab(st):
            s = (st or "").lower()
            if s in ("paid", "success"):
                return "success"
            if s in ("waiting_approve", "processing", "pending_review"):
                return "processing"
            if s in ("cancelled", "canceled", "expired", "rejected"):
                return "cancel"
            return "wait"

        def _status_label(st):
            s = (st or "").lower()
            if s in ("paid", "success"):
                return "สำเร็จ"
            if s in ("waiting_approve", "processing", "pending_review"):
                return "รอทำรายการ"
            if s in ("cancelled", "canceled"):
                return "ยกเลิกแล้ว"
            if s == "expired":
                return "หมดเวลาชำระเงิน"
            if s == "rejected":
                return "ถูกปฏิเสธ"
            return "ที่ต้องชำระ"

        def open_order_detail(oid: int):
            rows = self.db("""
                SELECT
                    oi.product_id,
                    IFNULL(p.name,''),
                    IFNULL(p.image_path,''),
                    oi.qty,
                    oi.price
                FROM order_items oi
                JOIN products p ON p.id = oi.product_id
                WHERE oi.order_id = ?
            """, (oid,), all=True)

            order_row = self.db("""
                SELECT
                    IFNULL(total, 0),
                    IFNULL(vat, 0),
                    IFNULL(grand_total, 0)
                FROM orders
                WHERE id = ?
            """, (oid,), one=True)

            if not rows:
                messagebox.showinfo("รายละเอียดคำสั่งซื้อ", "ไม่พบรายการสินค้าในคำสั่งซื้อนี้")
                return

            win2 = tk.Toplevel(self)
            win2.title(f"รายละเอียดคำสั่งซื้อ #{oid}")
            win2.configure(bg="#ffffff")
            win2.geometry("520x480")

            head = tk.Frame(win2, bg="#ffffff")
            head.pack(fill="x", padx=16, pady=(10, 6))
            tk.Label(
                head,
                text=f"คำสั่งซื้อ #{oid}",
                bg="#ffffff", fg="#111111",
                font=("Segoe UI", 14, "bold")
            ).pack(anchor="w")

            body = tk.Frame(win2, bg="#ffffff")
            body.pack(fill="both", expand=True, padx=12, pady=4)

            total_before_vat = 0.0
            for pid, name, img_path, qty, price in rows:
                line_total = float(price) * int(qty)
                total_before_vat += line_total

                rowf = tk.Frame(body, bg="#ffffff")
                rowf.pack(fill="x", pady=6)

                img_box = tk.Frame(rowf, width=72, height=72, bg="#f5f5f5")
                img_box.pack_propagate(False)
                img_box.pack(side="left")

                if img_path and os.path.exists(img_path):
                    im = load_image_cover(img_path, 72, 72)
                    if im:
                        lbl_img = tk.Label(img_box, image=im, bg="#f5f5f5")
                        lbl_img.image = im
                        lbl_img.pack(fill="both", expand=True)
                else:
                    tk.Label(img_box, text="", bg="#f5f5f5").pack(fill="both", expand=True)

                info = tk.Frame(rowf, bg="#ffffff")
                info.pack(side="left", fill="x", expand=True, padx=8)

                tk.Label(
                    info,
                    text=name,
                    bg="#ffffff", fg="#111111",
                    font=("Segoe UI", 11),
                    wraplength=320, justify="left", anchor="w"
                ).pack(anchor="w")

                tk.Label(
                    info,
                    text=f"x{qty}",
                    bg="#ffffff", fg="#9ca3af",
                    font=("Segoe UI", 10)
                ).pack(anchor="w")

                tk.Label(
                    rowf,
                    text=f"฿{line_total:,.2f}",
                    bg="#ffffff", fg="#111111",
                    font=("Segoe UI", 11, "bold")
                ).pack(side="right", padx=4)

            if order_row:
                db_total, db_vat, db_grand = order_row
                vat = float(db_vat or 0)
                grand_total = float(db_grand or 0)
            else:
                vat = 0.0
                grand_total = 0.0

            if not grand_total:
                if not vat:
                    vat = round(total_before_vat * 0.07, 2)
                grand_total = total_before_vat + vat

            tk.Frame(win2, bg="#f0f0f0", height=1).pack(fill="x", padx=12, pady=(4, 4))

            foot = tk.Frame(win2, bg="#ffffff")
            foot.pack(fill="x", padx=16, pady=(0, 12))

            row1 = tk.Frame(foot, bg="#ffffff")
            row1.pack(fill="x")
            tk.Label(row1, text="รวมคำสั่งซื้อ (ก่อน VAT)", bg="#ffffff", fg="#111111",
                    font=("Segoe UI", 11)).pack(side="left")
            tk.Label(row1, text=f"฿{total_before_vat:,.2f}", bg="#ffffff", fg="#111111",
                    font=("Segoe UI", 11)).pack(side="right")

            row2 = tk.Frame(foot, bg="#ffffff")
            row2.pack(fill="x")
            tk.Label(row2, text="ภาษีมูลค่าเพิ่ม (7%)", bg="#ffffff", fg="#111111",
                    font=("Segoe UI", 11)).pack(side="left")
            tk.Label(row2, text=f"฿{vat:,.2f}", bg="#ffffff", fg="#111111",
                    font=("Segoe UI", 11)).pack(side="right")

            row3 = tk.Frame(foot, bg="#ffffff")
            row3.pack(fill="x", pady=(4, 0))
            tk.Label(row3, text="รวมทั้งสิ้น (รวม VAT)", bg="#ffffff", fg="#111111",
                    font=("Segoe UI", 12, "bold")).pack(side="left")
            tk.Label(row3, text=f"฿{grand_total:,.2f}", bg="#ffffff", fg="#e53935",
                    font=("Segoe UI", 14, "bold")).pack(side="right")

        def open_receipt(oid: int):
            row = self.db("""
                SELECT
                    o.id,
                    IFNULL(o.payment_ref,''),
                    IFNULL(o.created_at,''),
                    IFNULL(o.total,0),
                    IFNULL(o.vat,0),
                    IFNULL(o.grand_total,0),
                    IFNULL(o.status,''),
                    COALESCE(u.full_name, u.username, ''),
                    IFNULL(u.email,''),
                    IFNULL(u.phone,'')
                FROM orders o
                LEFT JOIN users u ON u.id = o.user_id
                WHERE o.id = ?
            """, (oid,), one=True)

            if not row:
                messagebox.showerror("ใบเสร็จ", "ไม่พบคำสั่งซื้อ")
                return

            oid, ref, created, total, vat, grand_total, status, cust_name, cust_email, cust_phone = row

            if status_to_tab(status) != "success":
                messagebox.showwarning("ใบเสร็จ", "ใบเสร็จดูได้เฉพาะคำสั่งซื้อที่สำเร็จแล้ว")
                return

            total = float(total or 0)
            vat = float(vat or 0)
            grand_total = float(grand_total or 0)

            if not grand_total:
                if not vat:
                    vat = round(total * 0.07, 2)
                grand_total = total + vat

            items = self.db("""
                SELECT
                    p.name,
                    oi.qty,
                    COALESCE(p.discount_price, p.price) AS price
                FROM order_items oi
                JOIN products p ON p.id = oi.product_id
                WHERE oi.order_id = ?
            """, (oid,), all=True)

            if not items:
                messagebox.showinfo("ใบเสร็จ", "ไม่พบรายการสินค้าในคำสั่งซื้อนี้")
                return

            win2 = tk.Toplevel(self)
            win2.title(f"ใบเสร็จ Order #{oid}")
            win2.geometry("800x600")
            win2.configure(bg="#ffffff")

            PADX = 40

            container2 = tk.Frame(win2, bg="#ffffff")
            container2.pack(fill="both", expand=True, anchor="n")

            top = tk.Frame(container2, bg="#ffffff")
            top.pack(fill="x", padx=PADX, pady=(10, 5), anchor="n")

            left = tk.Frame(top, bg="#ffffff")
            left.pack(side="left", anchor="n")

            tk.Label(left, text="ร้านค้าผู้ให้บริการ", bg="#ffffff", fg="#000000",
                    font=("Segoe UI", 10, "bold")).pack(anchor="w")
            tk.Label(left, text="Elite Petanque SHOP", bg="#ffffff", fg="#000000",
                    font=("Segoe UI", 10)).pack(anchor="w")
            tk.Label(left, text="อีเมล: setthawut.kl@kkumail.com", bg="#ffffff", fg="#000000",
                    font=("Segoe UI", 9)).pack(anchor="w")
            tk.Label(left, text="เบอร์: 0954693042", bg="#ffffff", fg="#000000",
                    font=("Segoe UI", 9)).pack(anchor="w")
            tk.Label(left, text="Line ID: 0948346755", bg="#ffffff", fg="#000000",
                    font=("Segoe UI", 9)).pack(anchor="w")
            tk.Label(left, text="Facebook: setthawut dew", bg="#ffffff", fg="#000000",
                    font=("Segoe UI", 9)).pack(anchor="w")

            mid = tk.Frame(top, bg="#ffffff")
            mid.pack(side="left", expand=True, anchor="n")
            tk.Label(mid, text="ใบเสร็จรับเงิน (Receipt)", bg="#ffffff", fg="#000000",
                    font=("Segoe UI", 14, "bold")).pack()

            right = tk.Frame(top, bg="#ffffff")
            right.pack(side="right", anchor="ne")
            box = tk.Frame(right, bg="#000000", padx=14, pady=6)
            box.pack()
            tk.Label(box, text=f"เลขออเดอร์ #{oid}", bg="#000000", fg="#ffffff",
                    font=("Segoe UI", 10, "bold")).pack()

            cust = tk.Frame(container2, bg="#ffffff")
            cust.pack(fill="x", padx=PADX, pady=(0, 10), anchor="n")

            def crow(r, label, value):
                tk.Label(cust, text=label, bg="#ffffff", fg="#000",
                        font=("Segoe UI", 9)).grid(row=r, column=0, sticky="w", padx=(0, 24))
                tk.Label(cust, text=value or "-", bg="#ffffff", fg="#000",
                        font=("Segoe UI", 9)).grid(row=r, column=1, sticky="w")

            tk.Label(cust, text="รายละเอียดลูกค้า", bg="#ffffff", fg="#000",
                    font=("Segoe UI", 10, "bold")).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))
            crow(1, "ชื่อผู้สั่งซื้อ", cust_name)
            crow(2, "อีเมล", cust_email)
            crow(3, "เบอร์โทร", cust_phone)
            crow(4, "วันที่สั่งซื้อ", created)

            tk.Frame(win2, bg="#000000", height=1).pack(fill="x", padx=PADX, pady=(10, 6))

            table = tk.Frame(win2, bg="#ffffff")
            table.pack(fill="x", padx=PADX)

            headers = ["รายการสินค้า", "จำนวน", "ราคาต่อหน่วย", "จำนวนเงิน"]
            for c, h in enumerate(headers):
                tk.Label(
                    table,
                    text=h,
                    bg="#ffffff", fg="#000",
                    font=("Segoe UI", 9, "bold"),
                    anchor="w" if c == 0 else "e"
                ).grid(row=0, column=c, sticky="we", padx=2, pady=(0, 4))

            total_before_vat = 0.0
            r = 1
            for idx, (name, qty, price) in enumerate(items, start=1):
                qty = int(qty)
                price = float(price or 0)
                line_total = qty * price
                total_before_vat += line_total

                tk.Label(table, text=f"{idx}. {name}", bg="#ffffff", fg="#000",
                        font=("Segoe UI", 9), anchor="w").grid(row=r, column=0, sticky="w", padx=2, pady=2)
                tk.Label(table, text=str(qty), bg="#ffffff", fg="#000",
                        font=("Segoe UI", 9), anchor="e").grid(row=r, column=1, sticky="e", padx=2, pady=2)
                tk.Label(table, text=f"{price:,.2f} บาท", bg="#ffffff", fg="#000",
                        font=("Segoe UI", 9), anchor="e").grid(row=r, column=2, sticky="e", padx=2, pady=2)
                tk.Label(table, text=f"{line_total:,.2f} บาท", bg="#ffffff", fg="#000",
                        font=("Segoe UI", 9), anchor="e").grid(row=r, column=3, sticky="e", padx=2, pady=2)
                r += 1

            tk.Frame(container2, bg="#000000", height=1).pack(fill="x", padx=PADX, pady=(8, 4), anchor="n")

            summary = tk.Frame(container2, bg="#ffffff")
            summary.pack(fill="x", padx=PADX, pady=(0, 6), anchor="n")

            def line(label, value, bold=False, color="#000000"):
                f = tk.Frame(summary, bg="#ffffff")
                f.pack(fill="x", anchor="n")
                tk.Label(f, text=label, bg="#ffffff", fg="#000000",
                        font=("Segoe UI", 9 if not bold else 10, "bold" if bold else "normal")).pack(side="left")
                tk.Label(f, text=value, bg="#ffffff", fg=color,
                        font=("Segoe UI", 9 if not bold else 10, "bold" if bold else "normal")).pack(side="right")

            line("ทั้งหมด", f"{total_before_vat:,.2f} บาท")
            line("ภาษีมูลค่าเพิ่ม 7%", f"{vat:,.2f} บาท")
            line("ราคารวมภาษีมูลค่าเพิ่ม", f"{grand_total:,.2f} บาท", bold=True, color="#ff5722")

            tk.Label(container2, text="ขอบคุณที่ใช้บริการ (Thank you)",
                    bg="#ffffff", fg="#000000", font=("Segoe UI", 9)).pack(pady=(8, 8), anchor="n")

        def render_orders():
            orders = self.db("""
                SELECT
                    o.id,
                    o.total,
                    IFNULL(o.vat, 0),
                    IFNULL(o.grand_total, 0),
                    IFNULL(o.status, ''),
                    IFNULL(o.created_at, '')
                FROM orders o
                WHERE o.user_id = ?
                ORDER BY o.id DESC
            """, (uid,), all=True)

            for w in list_frame.winfo_children():
                w.destroy()

            active = current_tab.get()

            for btn in (btn_wait, btn_processing, btn_succ, btn_cancel):
                if btn._key == active:
                    btn.configure(bg="#ff5722", fg="#ffffff")
                else:
                    btn.configure(bg="#ffffff", fg="#ff5722")

            found = False

            for oid, total, vat, grand_total, status, created in orders:
                tab = status_to_tab(status)
                if tab != active:
                    continue
                found = True

                total = float(total or 0)
                vat = float(vat or 0)
                grand_total = float(grand_total or 0)

                if not grand_total:
                    if not vat:
                        vat = round(total * 0.07, 2)
                    grand_total = total + vat

                card = tk.Frame(
                    list_frame,
                    bg="#fff5f0" if active == "wait" else "#ffffff",
                    bd=0,
                    highlightthickness=1,
                    highlightbackground="#ffd0b8" if active == "wait" else "#e5e5e5",
                )
                card.pack(fill="x", pady=6, padx=4)

                top = tk.Frame(card, bg=card["bg"])
                top.pack(fill="x", padx=10, pady=(6, 2))

                tk.Label(
                    top,
                    text=f"Order #{oid}",
                    bg=card["bg"],
                    fg="#111111",
                    font=("Segoe UI", 11, "bold")
                ).pack(side="left")

                tk.Label(
                    top,
                    text=_status_label(status),
                    bg=card["bg"],
                    fg="#ff5722" if tab == "wait" else "#16a34a" if tab == "success" else "#9ca3af",
                    font=("Segoe UI", 10, "bold")
                ).pack(side="right")

                mid = tk.Frame(card, bg=card["bg"])
                mid.pack(fill="x", padx=10, pady=(0, 4))

                row_items = self.db(
                    "SELECT COUNT(*) FROM order_items WHERE order_id=?",
                    (oid,), one=True
                )
                item_count = row_items[0] if row_items else 0

                tk.Label(
                    mid,
                    text=f"สินค้ารวม {item_count} รายการ",
                    bg=card["bg"], fg="#444444",
                    font=("Segoe UI", 10)
                ).pack(anchor="w")

                tk.Label(
                    mid,
                    text=f"ยอดรวม (รวม VAT 7%) {grand_total:,.2f} บาท",
                    bg=card["bg"], fg="#000000",
                    font=("Segoe UI", 11, "bold")
                ).pack(anchor="w", pady=(0, 2))

                if created:
                    tk.Label(
                        mid,
                        text=f"วันที่สั่งซื้อ: {created}",
                        bg=card["bg"], fg="#9ca3af",
                        font=("Segoe UI", 9)
                    ).pack(anchor="w")

                bottom = tk.Frame(card, bg=card["bg"])
                bottom.pack(fill="x", padx=10, pady=(4, 8))

                if tab == "wait":
                    tk.Button(
                        bottom,
                        text="ชำระเงิน",
                        bg="#ff5722", fg="#ffffff",
                        activebackground="#e64a19",
                        relief="flat", padx=16, pady=4,
                        cursor="hand2",
                        command=lambda o=oid: PaymentWindow.open_for_order(self, o)
                    ).pack(side="right")

                elif tab == "success":
                    tk.Button(
                        bottom,
                        text="ใบเสร็จ",
                        bg="#ffffff", fg="#ff5722",
                        activebackground="#ffe4d5",
                        relief="flat", padx=12, pady=4,
                        cursor="hand2",
                        command=lambda o=oid: open_receipt(o)
                    ).pack(side="right")

                def bind_open(widget, order_id=oid):
                    if isinstance(widget, tk.Button):
                        return
                    widget.bind("<Button-1>", lambda e, o=order_id: open_order_detail(o))
                    for child in widget.winfo_children():
                        bind_open(child, order_id)

                bind_open(card)

            if not found:
                tk.Label(
                    list_frame,
                    text="ไม่มีคำสั่งซื้อในหมวดนี้",
                    bg="#ffffff", fg="#9ca3af",
                    font=("Segoe UI", 11)
                ).pack(pady=40)

        render_orders()

class SimplePage(Frame):
    def __init__(self, parent, text):
        super().__init__(parent, bg=BG)
        Label(self, text=text, bg=BG, fg="#111111",
              font=("Segoe UI", 18, "bold"), justify="center").pack(expand=True)

class ProfilePage(Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        self.editing = False  # โหมดดู/แก้ไข
        self.configure(bg="#f3f4f6")  # ทำให้พื้นหลังเต็มหน้าจอ

        # ช่องกรอกตอนแก้ไข (สร้างไว้ก่อน จะถูกวางตอน render เฉพาะโหมดแก้ไข)
        self._e_full = None
        self._e_email = None
        self._e_phone = None

    def _fetch_user(self):
        uid = self.app.current_user["id"]
        return self.app.db(
            "SELECT username, IFNULL(full_name,''), IFNULL(email,''), IFNULL(phone,''), IFNULL(profile_img,'') "
            "FROM users WHERE id=?",
            (uid,), one=True
        )

    def _pick_image(self):
        path = filedialog.askopenfilename(
            title="เลือกไฟล์รูปโปรไฟล์",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.webp")]
        )
        if not path:
            return
        uid = self.app.current_user["id"]
        self.app.db("UPDATE users SET profile_img=? WHERE id=?", (path, uid), commit=True)
        self.render()

    def _save(self):
        full = self._e_full.get().strip()
        email = self._e_email.get().strip()
        phone = self._e_phone.get().strip()

        uid = self.app.current_user["id"]
        self.app.db("UPDATE users SET full_name=?, email=?, phone=? WHERE id=?",
                    (full, email, phone, uid), commit=True)

        # sync ชื่อจริงกับ header ที่ใช้ใน app.current_user
        self.app.current_user["full_name"] = full or self.app.current_user["username"]

        messagebox.showinfo("โปรไฟล์", "บันทึกข้อมูลแล้ว")
        self.editing = False
        self.render()

    def _cancel(self):
        self.editing = False
        self.render()

    def _enter_edit(self):
        self.editing = True
        self.render()

    def render(self):
        # ล้างหน้าก่อน
        for w in self.winfo_children():
            w.destroy()
        # ---- ปุ่มสีเทาแบบ reuse ----
        BTN_BG = "#e5e7eb"
        BTN_HOVER = "#d1d5db"
        BTN_FG = "#111111"
        BTN_BORDER = "#9ca3af"

        def make_gray_btn(master, text, cmd):
            b = Button(
                master, text=text, command=cmd, cursor="hand2",
                bg=BTN_BG, fg=BTN_FG, relief="flat",
                padx=18, pady=8,
                bd=1, highlightthickness=1, highlightbackground=BTN_BORDER,
                font=("Segoe UI", 11, "bold")
            )
            b.bind("<Enter>", lambda e: b.config(bg=BTN_HOVER))
            b.bind("<Leave>", lambda e: b.config(bg=BTN_BG))
            return b

        if not self.app.current_user:
            Label(self, text="กรุณาเข้าสู่ระบบ", bg=BG, fg="red",
                  font=("Segoe UI", 16)).pack(pady=50)
            return

        username, full_name, email, phone, img_path = self._fetch_user()

                # ========= การ์ดกลาง =========
        card = Frame(self, bg=BG)
        card.place(relx=0.5, rely=0.45, anchor="center")

        # การ์ด + เส้นขอบอ่อน (สไตล์มุมมนทำได้ด้วย Canvas ถ้าต้องการขั้นต่อไป)
        card_inner = Frame(card, bg="#f3f4f6", width=460, height=420,
                    bd=0, highlightthickness=0)  # เอาขอบออกด้วย
        card_inner.pack()
        card_inner.pack_propagate(False)

        # ===== ส่วนหัว: รูป + ปุ่มเปลี่ยนรูป =====
        head = Frame(card_inner, bg="#f5f5f5")
        head.grid(row=0, column=0, pady=(24, 8))

        # รูปโปรไฟล์ "สี่เหลี่ยมเต็มพื้นที่"
        IMG_W, IMG_H = 200, 200
        img_box = Frame(head, bg="#f3f4f6", width=IMG_W, height=IMG_H)
        img_box.pack(anchor="center", pady=(0, 10))
        img_box.pack_propagate(False)

        pimg = None
        if img_path and os.path.exists(img_path):
            try:
                from PIL import Image, ImageTk
                im = Image.open(img_path).convert("RGB")
                w, h = im.size
                target_ratio = IMG_W / IMG_H
                img_ratio = w / h

                if img_ratio > target_ratio:
                    new_w = int(h * target_ratio)
                    left = (w - new_w) // 2
                    im = im.crop((left, 0, left + new_w, h))
                else:
                    new_h = int(w / target_ratio)
                    top = (h - new_h) // 2
                    im = im.crop((0, top, w, top + new_h))

                im = im.resize((IMG_W, IMG_H), Image.LANCZOS)
                pimg = ImageTk.PhotoImage(im)
            except:
                pimg = None

        if pimg:
            L = Label(img_box, image=pimg, bg="#f3f4f6")
            L.image = pimg
            L.pack(expand=True, fill="both")
        else:
            Label(img_box, text="[ไม่มีรูป]", bg="#e2e8f0", fg="#555",
                width=24, height=8).pack(expand=True, fill="both")

        # ปุ่มเปลี่ยนรูป (เรียก _pick_image ตรง ๆ ไม่ต้องมี holder)
        Button(
            head, text="เปลี่ยนรูป", relief="flat", cursor="hand2",
            bg="#f5f5f5", fg="#2563eb", activebackground="#f5f5f5",
            command=self._pick_image
        ).pack(anchor="center", pady=(6, 0))

        # USERNAME กลาง
        Label(card_inner, text=username.upper(),
        bg="#f5f5f5", fg="#111111", font=("Segoe UI", 13, "bold"))\
        .grid(row=1, column=0, pady=(8, 16))

        # ===== ส่วนข้อมูล (เรียงซ้ายตรงกัน) =====
        body = Frame(card_inner, bg="#f5f5f5")
        body.grid(row=2, column=0, sticky="w", padx=40)

        # ป้ายกำกับซ้ายชิดขวา / ค่าชิดซ้ายตรงบรรทัด
        def row_grid(r, label_text, text):
            Label(body, text=label_text, bg="#f5f5f5", fg="#111",
                font=("Segoe UI", 11, "bold"), anchor="e", width=10)\
                .grid(row=r, column=0, sticky="e", padx=(0, 8), pady=6)

            Label(body, text=text, bg="#f5f5f5", fg="#111",
                font=("Segoe UI", 11), anchor="w")\
                .grid(row=r, column=1, sticky="w", pady=6)

        if not self.editing:
            row_grid(0, "ชื่อจริง", full_name or "-")
            row_grid(1, "อีเมล", email or "-")
            row_grid(2, "เบอร์โทร", phone or "-")
               # ✅ ปุ่มแก้ไขข้อมูล อยู่ใต้ข้อมูลผู้ใช้
            btn_area = Frame(card_inner, bg="#f5f5f5")
            btn_area.grid(row=3, column=0, pady=(18, 12))
            make_gray_btn(btn_area, "แก้ไขข้อมูล", self._enter_edit).pack()

        else:
            # ฟอร์มแก้ไข
            def entry_row(r, label_text, var, txt):
                Label(body, text=label_text, bg="#f5f5f5", fg="#111",
                    font=("Segoe UI", 11, "bold"), anchor="e", width=10)\
                    .grid(row=r, column=0, sticky="e", padx=(0, 8), pady=6)
                wrap, e = pill_entry(body, txt, width=26)
                e.delete(0,"end"); e.insert(0,var or "")
                wrap.grid(row=r, column=1, sticky="w", pady=6)
                return e
            
            self._e_full = entry_row(0, "ชื่อจริง", full_name, "Full name")
            self._e_email = entry_row(1, "อีเมล", email, "Email")
            self._e_phone = entry_row(2, "เบอร์โทร", phone, "Phone number")
                # ✅ ปุ่มยกเลิก + บันทึก ตอนแก้ไข
            btns = Frame(card_inner, bg="#f5f5f5")
            btns.grid(row=3, column=0, pady=(18, 12))
            make_gray_btn(btns, "ยกเลิก", self._cancel).pack(side="left", padx=8)
            make_gray_btn(btns, "บันทึกข้อมูล", self._save).pack(side="left", padx=8)

# ---------- Run ----------
if __name__ == "__main__":
    app = App()
    app.mainloop()