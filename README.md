# Discord Mesaj Temizleyici

Discord'daki **kendi** mesajlarınızı sunucu/kanal veya DM bazında toplu silen masaüstü aracı.

> ⚠️ Kullanıcı tokeniyle otomasyon Discord Kullanım Koşulları'na aykırıdır; hesabınız kısıtlanabilir. Risk kullanıcıya aittir. Token hiçbir yere kaydedilmez — kimseyle paylaşmayın.

## Özellikler
- Sunucu: tüm sunucu veya birden çok kanal seçimi
- Direkt mesajlar: birebir ve grup DM'leri toplu temizleme, sonrasında DM'yi kapatma
- Filtreler: kelime, tarih aralığı, tür (link / dosya / görsel / embed)
- Deneme modu (silmeden listeler), JSON yedeği
- Hız sınırı yönetimi, durdur/devam, canlı ilerleme ve kayıt

## Kullanım
Hazır exe: [Releases](../../releases) sayfasından `DiscordMesajTemizleyici.exe` indirin.

Kaynaktan çalıştırma:
```powershell
pip install -r requirements.txt
python gui.py
```

Exe derleme:
```powershell
./build.ps1
```

## Yapı
- `core.py` — Discord API ve silme mantığı
- `gui.py` — customtkinter arayüzü
