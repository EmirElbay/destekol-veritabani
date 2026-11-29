import sqlite3
import json
import secrets
import string
from UpdateDB import get_connection, sifre_hashle

def kullanici_ekle(ad, soyad, tc_no, email, sifre, telefon, rol='Ikisi_De'):
    conn = get_connection()
    cursor = conn.cursor()
    sifre_hash = sifre_hashle(sifre)
    try:
        cursor.execute("""
            INSERT INTO Kullanicilar (Ad, Soyad, TC_No, E_Mail, Sifre_Hash, Telefon, Rol)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (ad, soyad, tc_no, email, sifre_hash, telefon, rol))
        conn.commit()
        return True, "Kullanıcı başarıyla kaydedildi.", cursor.lastrowid
    except sqlite3.IntegrityError:
        return False, "Bu E-posta, TC veya Telefon numarası zaten kayıtlı!", None
    finally:
        conn.close()

def ilan_ekle(sahip_id, ilan_ad, kategori_id, ozellikler_dict, toplam_adet=1):
    conn = get_connection()
    cursor = conn.cursor()
    ozellikler_json = json.dumps(ozellikler_dict, ensure_ascii=False)
    try:
        cursor.execute("""
            INSERT INTO Ilanlar (Sahip_ID, Ilan_Ad, Kategori_ID, Ozellikler, Toplam_Adet, Kalan_Adet)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (sahip_id, ilan_ad, kategori_id, ozellikler_json, toplam_adet, toplam_adet))
        conn.commit()
        return True, "Bağış ilanı açıldı, admin onayı bekliyor.", cursor.lastrowid
    except sqlite3.Error as e:
        return False, f"Hata: {e}", None
    finally:
        conn.close()

def talep_olustur(ilan_id, talep_eden_id, istenen_adet=1):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        # Kendi ilanına talep atmayı ve stok üstü talebi engelle
        cursor.execute("SELECT Sahip_ID, Kalan_Adet, Onay_Durumu FROM Ilanlar WHERE Ilan_ID = ?", (ilan_id,))
        ilan = cursor.fetchone()
        if not ilan:
            return False, "İlan bulunamadı.", None
        if ilan["Sahip_ID"] == talep_eden_id:
            return False, "Kendi ilanınıza talep oluşturamazsınız.", None
        if ilan["Onay_Durumu"] != 1:
            return False, "Bu ilan henüz onaylanmamış.", None
        if ilan["Kalan_Adet"] < istenen_adet:
            return False, f"Yetersiz stok! En fazla {ilan['Kalan_Adet']} adet talep edebilirsiniz.", None

        cursor.execute("""
            INSERT INTO Talepler (Ilan_ID, Talep_Eden_ID, Istenen_Adet)
            VALUES (?, ?, ?)
        """, (ilan_id, talep_eden_id, istenen_adet))
        conn.commit()
        return True, "Talebiniz başarıyla iletildi.", cursor.lastrowid
    except sqlite3.Error as e:
        return False, f"Hata: {e}", None
    finally:
        conn.close()

def bulusma_olustur(talep_id, bulusma_adresi, bulusma_tarihi, enlem=None, boylam=None):
    conn = get_connection()
    cursor = conn.cursor()
    teslim_kodu = ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(6))
    try:
        cursor.execute("""
            INSERT INTO Bulusmalar (Talep_ID, Bulusma_Adresi, Enlem, Boylam, Bulusma_Tarihi, Teslim_Kodu)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (talep_id, bulusma_adresi, enlem, boylam, bulusma_tarihi, teslim_kodu))
        conn.commit()
        return True, "Buluşma randevusu oluşturuldu.", teslim_kodu
    except sqlite3.IntegrityError:
        return False, "Bu talep için zaten bir buluşma randevusu mevcut.", None
    except sqlite3.Error as e:
        return False, f"Hata: {e}", None
    finally:
        conn.close()