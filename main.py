from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, Optional

import Insert
import select
import UpdateDB
import Delete

app = FastAPI(
    title="DestekOl Bağış Platformu API",
    description="Hem Web hem Mobil frontend ekiplerinin kullanacağı merkezi backend sistemi.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- PYDANTIC MODELLERİ ---

class KullaniciEkleModel(BaseModel):
    ad: str
    soyad: str
    tc_no: str
    email: str
    sifre: str
    telefon: str
    rol: Optional[str] = "Ikisi_De"

class LoginModel(BaseModel):
    email: str
    sifre: str

class IlanEkleModel(BaseModel):
    sahip_id: int
    ilan_ad: str
    kategori_id: int
    ozellikler: Dict[str, Any]
    toplam_adet: Optional[int] = 1

class TalepOlusturModel(BaseModel):
    ilan_id: int
    talep_eden_id: int
    istenen_adet: Optional[int] = 1

class BulusmaOlusturModel(BaseModel):
    talep_id: int
    bulusma_adresi: str
    bulusma_tarihi: str
    enlem: Optional[float] = None
    boylam: Optional[float] = None

class TeslimOnayModel(BaseModel):
    talep_id: int
    teslim_kodu: str

class KullaniciGuncelleModel(BaseModel):
    user_id: int
    yeni_telefon: Optional[str] = None
    yeni_email: Optional[str] = None


# --- AUTH & KULLANICI İŞLEMLERİ ---

@app.post("/api/kullanici/ekle", tags=["Kullanıcı & Auth"])
def api_kullanici_ekle(data: KullaniciEkleModel):
    durum, mesaj, user_id = Insert.kullanici_ekle(
        data.ad, data.soyad, data.tc_no, data.email, data.sifre, data.telefon, data.rol
    )
    if not durum:
        raise HTTPException(status_code=400, detail=mesaj)
    UpdateDB.log_ekle(user_id, "KAYIT_OLUSTURULDU", f"{data.email} sisteme kayıt oldu.")
    return {"durum": "basarili", "mesaj": mesaj, "user_id": user_id}

@app.post("/api/login", tags=["Kullanıcı & Auth"])
def api_login(data: LoginModel):
    kullanici = select.giris_yap(data.email, data.sifre)
    if not kullanici:
        raise HTTPException(status_code=401, detail="E-posta veya şifre hatalı!")
    UpdateDB.log_ekle(kullanici["User_ID"], "GIRIS_YAPILDI", f"{data.email} giriş yaptı.")
    return {"durum": "basarili", "kullanici": kullanici}

@app.put("/api/kullanici/guncelle", tags=["Kullanıcı & Auth"])
def api_kullanici_guncelle(data: KullaniciGuncelleModel):
    durum, mesaj = UpdateDB.kullanici_guncelle(data.user_id, data.yeni_telefon, data.yeni_email)
    if not durum:
        raise HTTPException(status_code=400, detail=mesaj)
    return {"durum": "basarili", "mesaj": mesaj}

@app.get("/api/kullanici/{user_id}/ilanlar", tags=["Kullanıcı & Auth"])
def api_kullanici_ilanlari(user_id: int):
    return {"durum": "basarili", "ilanlar": select.kullanici_ilanlarini_getir(user_id)}

@app.get("/api/kullanici/{user_id}/talepler", tags=["Kullanıcı & Auth"])
def api_kullanici_talepleri(user_id: int):
    return {"durum": "basarili", **select.kullanici_taleplerini_getir(user_id)}


# --- KATEGORİ & İLAN İŞLEMLERİ ---

@app.get("/api/kategoriler", tags=["İlanlar"])
def api_kategoriler():
    return {"durum": "basarili", "kategoriler": select.kategorileri_getir()}

@app.post("/api/ilan/ekle", tags=["İlanlar"])
def api_ilan_ekle(data: IlanEkleModel):
    durum, mesaj, ilan_id = Insert.ilan_ekle(
        data.sahip_id, data.ilan_ad, data.kategori_id, data.ozellikler, data.toplam_adet
    )
    if not durum:
        raise HTTPException(status_code=400, detail=mesaj)
    return {"durum": "basarili", "mesaj": mesaj, "ilan_id": ilan_id}

@app.get("/api/ilanlar/aktif", tags=["İlanlar"])
def api_aktif_ilanlar(kategori_id: Optional[int] = Query(None, description="Kategoriye göre filtrele")):
    veriler = select.aktif_ilanlari_getir(kategori_id)
    return {"durum": "basarili", "ilanlar": veriler}

@app.get("/api/ilanlar/onay-bekleyen", tags=["Admin"])
def api_onay_bekleyen_ilanlar():
    veriler = select.onay_bekleyen_ilanlari_getir()
    return {"durum": "basarili", "ilanlar": veriler}

@app.patch("/api/ilan/onayla/{ilan_id}", tags=["Admin"])
def api_ilan_onayla(ilan_id: int, durum: int = Query(..., description="1: Onayla, 0: Beklet/Reddet")):
    UpdateDB.ilan_onayla(ilan_id, durum)
    UpdateDB.log_ekle(None, "ILAN_ONAY_GUNCEL", f"{ilan_id} nolu ilanın onay durumu {durum} yapıldı.")
    return {"durum": "basarili", "mesaj": f"İlan onay durumu {durum} olarak güncellendi."}

@app.delete("/api/ilan/sil/{ilan_id}", tags=["İlanlar"])
def api_ilan_sil(ilan_id: int):
    durum, mesaj = Delete.ilan_sil(ilan_id)
    if not durum:
        raise HTTPException(status_code=400, detail=mesaj)
    return {"durum": "basarili", "mesaj": mesaj}


# --- TALEP & BULUŞMA İŞLEMLERİ ---

@app.post("/api/talep/olustur", tags=["Talepler & Buluşma"])
def api_talep_olustur(data: TalepOlusturModel):
    durum, mesaj, talep_id = Insert.talep_olustur(data.ilan_id, data.talep_eden_id, data.istenen_adet)
    if not durum:
        raise HTTPException(status_code=400, detail=mesaj)
    return {"durum": "basarili", "mesaj": mesaj, "talep_id": talep_id}

@app.post("/api/talep/onayla", tags=["Talepler & Buluşma"])
def api_talep_onayla(talep_id: int, ilan_id: Optional[int] = None):
    durum, mesaj = UpdateDB.talebi_onayla_ve_stok_dus(talep_id, ilan_id)
    if not durum:
        raise HTTPException(status_code=400, detail=mesaj)
    UpdateDB.log_ekle(None, "TALEP_ONAYLANDI", f"{talep_id} nolu talep onaylandı, stok düşürüldü.")
    return {"durum": "basarili", "mesaj": mesaj}

@app.post("/api/bulusma/olustur", tags=["Talepler & Buluşma"])
def api_bulusma_olustur(data: BulusmaOlusturModel):
    durum, mesaj, teslim_kodu = Insert.bulusma_olustur(
        data.talep_id, data.bulusma_adresi, data.bulusma_tarihi, data.enlem, data.boylam
    )
    if not durum:
        raise HTTPException(status_code=400, detail=mesaj)
    return {"durum": "basarili", "mesaj": mesaj, "teslim_kodu": teslim_kodu}

@app.post("/api/bulusma/teslim-onayla", tags=["Talepler & Buluşma"])
def api_teslim_onayla(data: TeslimOnayModel):
    durum, mesaj = UpdateDB.teslimati_tamamla(data.talep_id, data.teslim_kodu)
    if not durum:
        raise HTTPException(status_code=400, detail=mesaj)
    UpdateDB.log_ekle(None, "TESLIMAT_TAMAMLANDI", f"{data.talep_id} nolu talebin teslimatı kod ile onaylandı.")
    return {"durum": "basarili", "mesaj": mesaj}

@app.delete("/api/talep/sil/{talep_id}", tags=["Talepler & Buluşma"])
def api_talep_sil(talep_id: int):
    durum, mesaj = Delete.talep_sil(talep_id)
    if not durum:
        raise HTTPException(status_code=400, detail=mesaj)
    return {"durum": "basarili", "mesaj": mesaj}


# --- SİSTEM LOGLARI ---

@app.get("/api/sistem/loglar", tags=["Admin"])
def api_sistem_loglari(limit: int = Query(50, description="Kaç adet log getirilsin?")):
    veriler = select.sistem_loglarini_getir(limit)
    return {"durum": "basarili", "loglar": veriler}