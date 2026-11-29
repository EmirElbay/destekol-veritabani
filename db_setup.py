from pathlib import Path
import sqlite3

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "veritabani.db"

sql = r"""PRAGMA foreign_keys = ON;

-- 1. KULLANICILAR TABLOSU
CREATE TABLE IF NOT EXISTS Kullanicilar (
    User_ID INTEGER PRIMARY KEY AUTOINCREMENT,
    Ad TEXT NOT NULL,
    Soyad TEXT NOT NULL,
    TC_No TEXT UNIQUE,
    E_Mail TEXT UNIQUE NOT NULL,
    Sifre_Hash TEXT NOT NULL,
    Telefon TEXT UNIQUE CHECK (
        Telefon IS NULL OR (
            length(trim(Telefon)) BETWEEN 10 AND 11 
            AND Telefon NOT GLOB '*[^0-9]*'
        )
    ),
    Rol TEXT CHECK (Rol IN ('Bagisci', 'BagisAlan', 'Ikisi_De')) DEFAULT 'Ikisi_De',
    Bagis_Yapma_Sayisi INTEGER DEFAULT 0,
    Bagis_Alma_Sayisi INTEGER DEFAULT 0,
    Puan_Durumu INTEGER DEFAULT 0,
    Kayit_Tarihi DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 2. KATEGORİLER TABLOSU
CREATE TABLE IF NOT EXISTS Kategoriler (
    Kategori_ID INTEGER PRIMARY KEY AUTOINCREMENT,
    Kategori_Ad TEXT NOT NULL UNIQUE,
    Aciklama TEXT
);

-- Varsayılan Kategoriler
INSERT OR IGNORE INTO Kategoriler (Kategori_Ad, Aciklama) VALUES 
    ('Giyim & Ayakkabı', 'Kışlık, yazlık kıyafet ve ayakkabılar'),
    ('Ev Eşyası & Mobilya', 'Beyaz eşya, koltuk, masa ve ev gereçleri'),
    ('Kitap & Kırtasiye', 'Ders kitapları, romanlar ve okul malzemeleri'),
    ('Elektronik', 'Telefon, bilgisayar ve küçük ev aletleri'),
    ('Gıda & Erzak', 'Kuru gıda ve temel ihtiyaç kolileri'),
    ('Diğer', 'Diğer bağış kategorileri');

-- 3. İLANLAR TABLOSU
CREATE TABLE IF NOT EXISTS Ilanlar (
    Ilan_ID INTEGER PRIMARY KEY AUTOINCREMENT,
    Sahip_ID INTEGER NOT NULL,
    Ilan_Ad TEXT NOT NULL,
    Kategori_ID INTEGER NOT NULL,
    Ozellikler TEXT,
    Toplam_Adet INTEGER NOT NULL DEFAULT 1,
    Kalan_Adet INTEGER NOT NULL CHECK (Kalan_Adet >= 0 AND Kalan_Adet <= Toplam_Adet),
    Onay_Durumu INTEGER NOT NULL DEFAULT 0,
    Ilan_Durumu TEXT CHECK (Ilan_Durumu IN ('Aktif', 'Tukendi', 'Pasif')) DEFAULT 'Aktif',
    Kayit_Tarihi DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (Sahip_ID) REFERENCES Kullanicilar(User_ID) ON DELETE CASCADE,
    FOREIGN KEY (Kategori_ID) REFERENCES Kategoriler(Kategori_ID)
);

-- 4. TALEPLER TABLOSU
CREATE TABLE IF NOT EXISTS Talepler (
    Talep_ID INTEGER PRIMARY KEY AUTOINCREMENT,
    Ilan_ID INTEGER NOT NULL,
    Talep_Eden_ID INTEGER NOT NULL,
    Istenen_Adet INTEGER NOT NULL DEFAULT 1,
    Durum TEXT CHECK (Durum IN ('Beklemede', 'Onaylandi', 'Reddedildi', 'Teslim_Edildi')) DEFAULT 'Beklemede',
    Talep_Tarihi DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (Ilan_ID) REFERENCES Ilanlar(Ilan_ID) ON DELETE CASCADE,
    FOREIGN KEY (Talep_Eden_ID) REFERENCES Kullanicilar(User_ID) ON DELETE CASCADE
);

-- 5. BULUŞMALAR TABLOSU
CREATE TABLE IF NOT EXISTS Bulusmalar (
    Bulusma_ID INTEGER PRIMARY KEY AUTOINCREMENT,
    Talep_ID INTEGER NOT NULL UNIQUE,
    Bulusma_Adresi TEXT NOT NULL,
    Enlem REAL,
    Boylam REAL,
    Bulusma_Tarihi TEXT NOT NULL,
    Durum TEXT CHECK (
        Durum IN ('Randevu_Olusturuldu', 'Tamamlandi', 'Iptal_Edildi', 'Gelinmedi')
    ) DEFAULT 'Randevu_Olusturuldu',
    Teslim_Kodu TEXT,
    FOREIGN KEY (Talep_ID) REFERENCES Talepler(Talep_ID) ON DELETE CASCADE
);

-- 6. SİSTEM LOGLARI TABLOSU
CREATE TABLE IF NOT EXISTS Sistem_Loglari (
    Log_ID INTEGER PRIMARY KEY AUTOINCREMENT,
    User_ID INTEGER,
    Islem_Turu TEXT NOT NULL,
    Detay TEXT,
    IP_Adresi TEXT,
    Zaman_Damgasi DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (User_ID) REFERENCES Kullanicilar(User_ID) ON DELETE SET NULL
);
"""

if __name__ == "__main__":
    conn = None
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.executescript(sql)
        with open(BASE_DIR / "trigger.txt", encoding="utf-8") as f:
            conn.executescript(f.read())
        conn.commit()
        print("Veritabanı, varsayılan kategoriler ve tüm trigger'lar başarıyla oluşturuldu!")
    except sqlite3.Error as e:
        print(f"Bir hata oluştu: {e}")
    finally:
        if conn:
            conn.close()