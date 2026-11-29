import json
from UpdateDB import get_connection, sifre_hashle

def giris_yap(email: str, sifre: str):
    conn = get_connection()
    cursor = conn.cursor()
    sifre_hash = sifre_hashle(sifre)
    cursor.execute("""
        SELECT User_ID, Ad, Soyad, E_Mail, Telefon, Rol, Bagis_Yapma_Sayisi, Bagis_Alma_Sayisi, Puan_Durumu
        FROM Kullanicilar
        WHERE E_Mail = ? AND Sifre_Hash = ?
    """, (email, sifre_hash))
    user = cursor.fetchone()
    conn.close()
    return dict(user) if user else None

def kategorileri_getir():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT Kategori_ID, Kategori_Ad, Aciklama FROM Kategoriler ORDER BY Kategori_ID ASC")
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows

def aktif_ilanlari_getir(kategori_id=None):
    conn = get_connection()
    cursor = conn.cursor()
    if kategori_id:
        cursor.execute("""
            SELECT i.Ilan_ID, i.Ilan_Ad, i.Kalan_Adet, i.Toplam_Adet, i.Ozellikler, i.Kayit_Tarihi,
                   k.Kategori_Ad, u.Ad || ' ' || u.Soyad AS Bagisci_Adi, u.Puan_Durumu AS Bagisci_Puani
            FROM Ilanlar i
            JOIN Kategoriler k ON i.Kategori_ID = k.Kategori_ID
            JOIN Kullanicilar u ON i.Sahip_ID = u.User_ID
            WHERE i.Onay_Durumu = 1 AND i.Ilan_Durumu = 'Aktif' AND i.Kategori_ID = ?
            ORDER BY i.Kayit_Tarihi DESC
        """, (kategori_id,))
    else:
        cursor.execute("""
            SELECT i.Ilan_ID, i.Ilan_Ad, i.Kalan_Adet, i.Toplam_Adet, i.Ozellikler, i.Kayit_Tarihi,
                   k.Kategori_Ad, u.Ad || ' ' || u.Soyad AS Bagisci_Adi, u.Puan_Durumu AS Bagisci_Puani
            FROM Ilanlar i
            JOIN Kategoriler k ON i.Kategori_ID = k.Kategori_ID
            JOIN Kullanicilar u ON i.Sahip_ID = u.User_ID
            WHERE i.Onay_Durumu = 1 AND i.Ilan_Durumu = 'Aktif'
            ORDER BY i.Kayit_Tarihi DESC
        """)
    ilanlar = []
    for row in cursor.fetchall():
        item = dict(row)
        item["Ozellikler"] = json.loads(item["Ozellikler"]) if item["Ozellikler"] else {}
        ilanlar.append(item)
    conn.close()
    return ilanlar

def onay_bekleyen_ilanlari_getir():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT i.Ilan_ID, k.Ad || ' ' || k.Soyad AS Sahip, i.Ilan_Ad, i.Toplam_Adet, kat.Kategori_Ad
        FROM Ilanlar i
        JOIN Kullanicilar k ON i.Sahip_ID = k.User_ID
        JOIN Kategoriler kat ON i.Kategori_ID = kat.Kategori_ID
        WHERE i.Onay_Durumu = 0
    """)
    ilanlar = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return ilanlar

def kullanici_ilanlarini_getir(user_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT i.Ilan_ID, i.Ilan_Ad, i.Toplam_Adet, i.Kalan_Adet, i.Onay_Durumu, i.Ilan_Durumu, k.Kategori_Ad
        FROM Ilanlar i
        JOIN Kategoriler k ON i.Kategori_ID = k.Kategori_ID
        WHERE i.Sahip_ID = ?
        ORDER BY i.Kayit_Tarihi DESC
    """, (user_id,))
    ilanlar = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return ilanlar

def kullanici_taleplerini_getir(user_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    # Kullanıcının yaptığı talepler
    cursor.execute("""
        SELECT t.Talep_ID, t.Istenen_Adet, t.Durum, t.Talep_Tarihi, i.Ilan_Ad,
               b.Bulusma_Adresi, b.Bulusma_Tarihi, b.Teslim_Kodu
        FROM Talepler t
        JOIN Ilanlar i ON t.Ilan_ID = i.Ilan_ID
        LEFT JOIN Bulusmalar b ON t.Talep_ID = b.Talep_ID
        WHERE t.Talep_Eden_ID = ?
        ORDER BY t.Talep_Tarihi DESC
    """, (user_id,))
    giden_talepler = [dict(row) for row in cursor.fetchall()]

    # Kullanıcının ilanlarına gelen talepler
    cursor.execute("""
        SELECT t.Talep_ID, t.Istenen_Adet, t.Durum, t.Talep_Tarihi, i.Ilan_Ad,
               u.Ad || ' ' || u.Soyad AS Talep_Eden, b.Bulusma_Adresi, b.Bulusma_Tarihi
        FROM Talepler t
        JOIN Ilanlar i ON t.Ilan_ID = i.Ilan_ID
        JOIN Kullanicilar u ON t.Talep_Eden_ID = u.User_ID
        LEFT JOIN Bulusmalar b ON t.Talep_ID = b.Talep_ID
        WHERE i.Sahip_ID = ?
        ORDER BY t.Talep_Tarihi DESC
    """, (user_id,))
    gelen_talepler = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return {"giden_talepler": giden_talepler, "gelen_talepler": gelen_talepler}

def sistem_loglarini_getir(limit=50):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT Log_ID, User_ID, Islem_Turu, Detay, Zaman_Damgasi 
        FROM Sistem_Loglari 
        ORDER BY Zaman_Damgasi DESC LIMIT ?
    """, (limit,))
    loglar = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return loglar