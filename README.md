# 📊 Image to Excel Bot — BEPUL VERSIYA
## Grok | Kuniga 1500 ta jadval | Karta kerak emas

---

## 🆓 Nega bepul?

Bu versiya **Grok* modelidan foydalanadi:
- ✅ Kuniga **1,500 ta** rasm tahlili — bepul
- ✅ Kredit karta **talab etilmaydi**
- ✅ Har kuni **yangilanadi** (UTC 00:00 da)
- ✅ Ro'yxatdan o'tish 1 daqiqa

---

## 📁 Fayl strukturasi

```
image_to_excel_bot/
│
├── main.py                    ← Bot ishga tushirish nuqtasi
├── config.py                  ← .env dan sozlamalar
├── requirements.txt           ← Kerakli kutubxonalar
├── .env.example               ← Nusxa olib .env qiling
│
├── handlers/
│   ├── auth.py                ← Foydalanuvchi ruxsati
│   ├── start_handler.py       ← /start va /help
│   └── image_handler.py       ← Rasm qayta ishlash
│
├── services/
│   ├── gemini_service.py      ← Google Gemini AI (BEPUL)
│   ├── excel_service.py       ← Excel fayl yaratish
│   └── report_service.py      ← Kanal hisobotlari
│
└── utils/
    └── logger.py              ← Log yozish
```

---

## ⚡ O'rnatish (5 qadam)

### 1. Papkani oching
```bash
cd image_to_excel_bot
```

### 2. Virtual muhit
```bash
python -m venv venv

# Linux/Mac:
source venv/bin/activate

# Windows:
venv\Scripts\activate
```

### 3. Kutubxonalar
```bash
pip install -r requirements.txt
```

### 4. .env faylini sozlang
```bash
cp .env.example .env
```

`.env` ni matn muharririda oching va to'ldiring:

```env
BOT_TOKEN=...
GEMINI_API_KEY=...
ALLOWED_USER_IDS=123456789
REPORT_CHANNEL_ID=@kanalingiz
```

### 5. Botni ishga tushiring
```bash
python main.py
```

---

## 🔑 API kalitlarni qayerdan olish

### Telegram Bot Token
1. Telegram → [@BotFather](https://t.me/BotFather)
2. `/newbot` → nom bering → token oling

### Gemini API Key (BEPUL)
1. **[aistudio.google.com](https://aistudio.google.com/app/apikey)** ga kiring
2. Google akkaunt bilan kiring
3. **"Create API Key"** bosing
4. Kalitni nusxa oling → `.env` ga qo'ying

> ⚠️ Google akkaunt bo'lmasa → gmail.com da bepul yarating

### Foydalanuvchi ID
1. Telegram → [@userinfobot](https://t.me/userinfobot)
2. `/start` → ID raqamingizni ko'rsatadi

### Hisobot kanali
1. Telegram → yangi kanal yarating
2. Botni **admin** qilib qo'shing (xabar yuborish huquqi bilan)
3. `.env` ga: `REPORT_CHANNEL_ID=@kanalname`

---

## 📊 Kunlik limitlar

| | Bepul |
|---|---|
| Kunlik rasm tahlili | **1,500 ta** |
| Minutiga so'rovlar | 15 ta |
| Narx | **$0** |
| Karta | Kerak emas |
| Yangilanish | Har kuni (UTC 00:00) |

---

## 🖥️ Doimiy ishlash (Linux server)

```bash
# systemd service yarating
sudo nano /etc/systemd/system/excel_bot.service
```

```ini
[Unit]
Description=Image to Excel Bot (Gemini Free)
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/image_to_excel_bot
ExecStart=/home/ubuntu/image_to_excel_bot/venv/bin/python main.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable excel_bot
sudo systemctl start excel_bot

# Holat tekshirish
sudo systemctl status excel_bot

# Loglarni ko'rish
sudo journalctl -u excel_bot -f
```

---

## ❓ Ko'p beriladigan savollar

**Kredit karta kerakmi?**
Yo'q. Gemini API bepul tarifda karta talab etilmaydi.

**Kunlik 1500 ta yetadimi?**
Ha. Oddiy foydalanishda bu juda ko'p. Bir kunda 1500 ta jadval qayta ishlash juda ko'p.

**Limit tugasa nima bo'ladi?**
Bot xato xabar beradi. Ertasi kuni limit yangilanadi.

**Ma'lumotlarim saqlanadimi?**
Google bepul tarifda ma'lumotlarni model o'qitish uchun ishlatishi mumkin. Maxfiy ma'lumotlar uchun to'liq tarifga o'ting.
