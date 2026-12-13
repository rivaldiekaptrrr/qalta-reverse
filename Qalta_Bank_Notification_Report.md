# Laporan Analisis & Blueprint: Fitur Auto-Catat Notifikasi Bank / E-Wallet — Qalta APK

Dokumen ini membedah cara kerja fitur **Android Bank Notifications (`bank_push`)** pada aplikasi **Qalta (`com.tokkozhin.qaltaapp` v2.3.1, build 35)** berdasarkan hasil analisis statis terhadap [AndroidManifest_decoded.xml](file:///c:/Rivaldi/qalta-reverse/analysis/AndroidManifest_decoded.xml), `classes2.dex`, serta [index.android.bundle](file:///c:/Rivaldi/qalta-reverse/Qalta_extracted/assets/index.android.bundle) (Hermes Bytecode v99).

Dokumen ini juga dilengkapi panduan adaptasi dan penyempurnaan jika ingin mengimplementasikan fitur serupa di aplikasi **Trackit** (khusus ekosistem bank & e-wallet Indonesia seperti BCA, Mandiri, BRI, BNI, Jago, SeaBank, GoPay, OVO, DANA, dan ShopeePay).

---

## 1. Gambaran Besar Arsitektur

Berbeda dengan fitur *Scan Struk* yang mengirim gambar ke AI (`openai` Edge Function), fitur **Notifikasi Bank / E-Wallet di Qalta berjalan 100% lokal di perangkat (on-device)** — **tanpa AI API, tanpa internet, dan tanpa otomatis menulis langsung ke tabel transaksi**.

Qalta menerapkan model **"Capture in Background → Queue Locally → Regex Parse → User Review → Save"**:

```mermaid
flowchart TD
    A["Notifikasi Bank/E-Wallet Masuk<br/>(OS Android)"] --> B["BankNotificationListener.onNotificationPosted()<br/>(Android NotificationListenerService)"]
    B --> C{"Package ada di<br/>SharedPreferences 'packages'?"}
    C -- "Tidak" --> Z["Abaikan"]
    C -- "Ya" --> D{"isOngoing() atau<br/>FLAG_GROUP_SUMMARY (512)?"}
    D -- "Ya" --> Z
    D -- "Tidak" --> E["Ekstrak extras: title + bigText/text<br/>Normalisasi whitespace & potong <= 2000 char"]
    E --> F{"Lolos Filter Regex Native?<br/>Match keyword beli AND Not OTP/kode"}
    F -- "Tidak" --> Z
    F -- "Ya" --> G["Buat key unik: sbn.key : postTime : hash<br/>Simpan ke NoBackupFilesDir/bank-notification-items.json<br/>(Retensi 7 hari, maks 100 item)"]

    H["User buka Automation -> Bank notifications<br/>(AndroidBankNotifications + useFocusEffect)"] --> I["QaltaBankNotifications.getState()"]
    I --> J["Kembalikan: enabled, packages, apps, items"]
    J --> K["JS parseBankExpense(item.text)<br/>(Cek kata beli, tolak refund/OTP, skip saldo, ekstrak nominal + mata uang)"]
    K --> L["Tampilkan daftar 'For review'"]
    L -- "Tap 'Review'" --> M["Buka Form Transaksi<br/>{ type, amount, date, bankNotificationKey }"]
    M -- "Tap 'Save'" --> N["createTransaction(..., origin: 'bank_push')<br/>+ removeItem(bankNotificationKey)"]
    L -- "Tap 'Remove'" --> O["QaltaBankNotifications.removeItem(key)"]
```

---

## 2. Lapisan Native Android (`classes2.dex` & Manifest)

### 2.1 Deklarasi `AndroidManifest.xml`
Pada [AndroidManifest_decoded.xml](file:///c:/Rivaldi/qalta-reverse/analysis/AndroidManifest_decoded.xml#L345-L350), Qalta mendaftarkan `NotificationListenerService`:

```xml
<service
    android:label="Qalta"
    android:name="expo.modules.qaltabanknotifications.BankNotificationListener"
    android:permission="android.permission.BIND_NOTIFICATION_LISTENER_SERVICE"
    android:exported="false">
    <intent-filter>
        <action android:name="android.service.notification.NotificationListenerService" />
    </intent-filter>
</service>
```

### 2.2 Penyaringan di `BankNotificationListener.onNotificationPosted`
Kelas `expo.modules.qaltabanknotifications.BankNotificationListener` (pada `classes2.dex`) menjalankan penyaringan berlapis sebelum menyimpan notifikasi:

1. **Whitelist Aplikasi (`packages`):**
   - Membaca `SharedPreferences("qalta_bank_notifications", MODE_PRIVATE)` key `"packages"` (`StringSet`).
   - Jika `sbn.packageName` tidak ada dalam daftar aplikasi yang dipilih user, notifikasi langsung diabaikan.
2. **Filter Status Notifikasi:**
   - Mengabaikan `sbn.isOngoing()` (notifikasi persisten seperti pemutar musik / layanan berjalan).
   - Mengabaikan `(sbn.notification.flags & 512) != 0` (`512` = `0x200` = `Notification.FLAG_GROUP_SUMMARY`), agar notifikasi ringkasan grup (*"3 pesan baru"*) tidak tercatat ganda bersama notifikasi anak-anaknya.
3. **Ekstraksi & Normalisasi Teks:**
   - Mengambil `android.title` dan `android.bigText` (fallback ke `android.text`) dari `notification.extras`.
   - Menggabungkan `title + "\n" + body`, menormalisasi spasi/baris (`Lcyb;->b1`), lalu memotong maksimal **2.000 karakter**.
4. **Filter Regex Native (`Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE`, flag `66`):**
   - **Wajib cocok (Positif):**
     ```regex
     покупк|оплат|списан|расход|pokupka|purchase|\bpaid\b|\bspent\b|\bdebited\b
     ```
   - **Wajib tidak cocok (Anti-OTP / Keamanan):**
     ```regex
     код|парол|подтверд|verification|password|one.time|\botp\b
     ```
   - *Catatan keamanan penting:* Qalta secara eksplisit memblokir notifikasi kode OTP / verifikasi agar kode sensitif tidak pernah disimpan ke file antrean.
5. **Deduplikasi & Batas Retensi:**
   - Membentuk key unik: `"${sbn.key}:${sbn.postTime}:${normalizedText.hashCode()}"`.
   - Membuang item lama yang usianya lebih dari **7 hari** (`604_800_000` ms).
   - Mengecek duplikat berdasarkan `key`.
   - Membatasi antrean maksimal **100 item terbaru** (`Math.max(0, length - 100)`).

### 2.3 Media Penyimpanan Antrean (`bank-notification-items.json`)
- Daftar aplikasi terpilih (`packages`) disimpan di `SharedPreferences("qalta_bank_notifications")`.
- Daftar item notifikasi yang tertangkap **tidak** disimpan di `SharedPreferences` maupun SQLite utama, melainkan di file JSON terpisah:
  - Lokasi: `context.getNoBackupFilesDir()/bank-notification-items.json`
  - Penulisan/pembacaan memakai **`android.util.AtomicFile`** (`openRead`, `startWrite`, `finishWrite`, `failWrite`) agar file JSON tidak korup jika service background dan UI membacanya bersamaan, serta agar tidak ikut ter-backup oleh Android Auto Backup.
- Format tiap elemen JSON di dalam array:
  ```json
  {
    "key": "0|com.bank.app|12345|null|10234:1797160000000:987654321",
    "packageName": "com.bank.app",
    "text": "Pembelian Rp50.000 di Kopi Kenangan",
    "time": 1797160000000
  }
  ```

### 2.4 Jembatan Expo Native Module (`QaltaBankNotifications`)
Di JavaScript (`func[4887]`), modul native diakses lewat `requireOptionalNativeModule('QaltaBankNotifications')` (`Lam0` di `classes2.dex`) yang mengekspor 4 `AsyncFunction`:

| Method | Perilaku di Native (`classes2.dex`) |
|---|---|
| `getState()` | 1. Membersihkan item `> 7 hari` di `bank-notification-items.json`.<br/>2. Mengecek izin listener dengan membaca `Settings.Secure.getString(contentResolver, "enabled_notification_listeners")` dan mencocokkan `ComponentName` (`packageName` & `BankNotificationListener`).<br/>3. Mengambil daftar aplikasi launcher terinstal via `PackageManager.queryIntentActivities(Intent(ACTION_MAIN).addCategory(CATEGORY_LAUNCHER))` (kecuali package Qalta sendiri) menjadi `{ packageName, label }`.<br/>4. Mengembalikan `{ enabled, packages, apps, items }`. |
| `openSettings()` | Membuka pengaturan sistem Android `android.settings.ACTION_NOTIFICATION_LISTENER_SETTINGS` (`FLAG_ACTIVITY_NEW_TASK`). |
| `setPackages(packages)` | Menyimpan `StringSet` ke `SharedPreferences("qalta_bank_notifications")` key `"packages"`, sekaligus menyaring `bank-notification-items.json` agar hanya menyisakan item dari package yang masih dipilih. |
| `removeItem(key)` | Menghapus 1 item dengan `key` tersebut dari `bank-notification-items.json` (dipakai saat user menekan **Remove** atau setelah transaksi selesai di-**Save**). |

---

## 3. Lapisan JavaScript: Parser `parseBankExpense`, UI, & Alur Simpan

### 3.1 UI & Siklus Refresh (`AutomationScreen` & `AndroidBankNotifications`)
- Di layar **Settings → Automation**, bagian **Bank notifications · Android** dirender oleh `AndroidBankNotifications` (`func[34040]`).
- Memakai `useFocusEffect` dan `AppState.addEventListener('change', ...)` (`func[49161]`) agar setiap kali user kembali dari halaman *Notification Access Settings* Android atau kembali ke app, `getState()` otomatis dipanggil ulang dan daftar **For review** langsung ter-update.
- User dapat mencari aplikasi terinstal (*"Search apps"*) dan mencentang (`☐` / `☑`) bank/e-wallet mana saja yang ingin dipantau (`updatePackages` `func[60163]`).
- Menampilkan disclaimer privasi: *"Qalta collects new notifications only from apps you select, on this device. Android grants access to all notifications. Review recognized purchases..."*

### 3.2 Parser Pengeluaran di Klien (`parseBankExpense` — `func[34041]`, `func[5238]`, `func[49169]`)
Setiap item di daftar *For review* diparsing di JS menggunakan 4 pola regex:

1. **Regex Keyword Pengeluaran (`strings[102975]`):**
   ```regex
   (?:покупк|оплат|списан|расход|pokupka|purchase|\bpaid\b|\bspent\b|\bdebited\b)
   ```
2. **Regex Pengecualian / Non-Pengeluaran (`strings[102976]`):**
   ```regex
   (?:пополнен|зачислен|возврат|отмен|отказ|отклон|неуспеш|не выполн|ожида|напомин|подтверд|код|лимит|перевод|получение наличн|credited|deposit|refund|reversal|declin|failed|pending|due|remind|verification|transfer|withdraw)
   ```
   *(Menolak top-up/masuk, refund, gagal/ditolak, pending, reminder, OTP, limit, transfer antar rekening, dan tarik tunai.)*
3. **Regex Penanda Saldo (`strings[102974]`):**
   ```regex
   (?:баланс|доступно|остаток|balance|available)
   ```
   *(Dipakai untuk memfilter angka yang merujuk pada sisa saldo agar tidak salah dianggap sebagai nominal belanja.)*
4. **Regex Ekstraksi Nominal + Mata Uang (`strings[102973]`):**
   ```regex
   (?:(USD|EUR|GBP|KZT|RUB|KRW|[$€£₸₽₩])\s*([\d]+(?:[\s\u00a0\u202f,.'’]\d+)*)|([\d]+(?:[\s\u00a0\u202f,.'’]\d+)*)\s*(USD|EUR|GBP|KZT|RUB|KRW|тг|руб(?:\.|лей|ля)?|р\.|[$€£₸₽₩]))
   ```
- Setelah cocok, `func[49169]` memeriksa posisi `lastIndexOf(',')` dan `lastIndexOf('.')` untuk menormalkan pemisah ribuan vs desimal, menormalkan simbol mata uang ke kode ISO (`toUpperCase()`), dan memvalidasi angka dengan `Number.isFinite` (`func[49170]`).
- **Jika berhasil dikenali (`func[49168]`):** Tombol menampilkan **`Review <nominal>`**.
- **Jika gagal dikenali:** Menampilkan teks *"Could not confidently identify an expense."* dengan tombol **Remove**.

### 3.3 Alur Review hingga Tersimpan (`SaveButton` & `bank_push`)
1. Saat user menekan **Review** (`func[49168]`), aplikasi membuka layar form transaksi dengan parameter rute:
   `{ type, amount, date, bankNotificationKey }`.
2. Di form transaksi (`SaveButton` `func[33067]` → `func[62338]`):
   - Memanggil `createTransaction(...)` ke SQLite dengan penanda asal **`origin: 'bank_push'`** (di UI riwayat tampil dengan label `spaces.history_origin_bank_push`).
   - Memanggil `incrementCountTransactions()`.
   - Memanggil `bankNotifications.removeItem(bankNotificationKey)` sehingga notifikasi langsung hilang dari daftar *For review*.

---

## 4. Temuan Kritis & Kelemahan Qalta untuk Konteks Indonesia

Dari regex di atas (`BankNotificationListener` & `parseBankExpense`), terlihat jelas mengapa fitur ini di Qalta **tidak langsung berfungsi untuk bank & e-wallet Indonesia**:

1. **Tidak mendukung kata kunci bahasa Indonesia:**
   - Regex hanya mengenal bahasa Rusia, Kazakh transliterasi, dan Inggris (`покупк|оплат|списан|расход|pokupka|purchase|paid|spent|debited`).
   - Notifikasi di Indonesia umumnya memakai kata: *`pembayaran`, `transaksi berhasil`, `bayar`, `qris`, `debit`, `pembelian`, `tagihan`, `sukses`, `rp`*.
2. **Tidak mendukung `Rp` / `IDR`:**
   - Regex mata uang (`102973`) hanya mendukung `USD`, `EUR`, `GBP`, `KZT`, `RUB`, `KRW` (`$`, `€`, `£`, `₸`, `₽`, `₩`, `тг`, `руб`). Notifikasi seperti `"Pembayaran QRIS Rp25.000 di Kopi Kenangan berhasil"` akan gagal diekstrak.
3. **Transfer / Top-up Diblokir & Tidak Ada Pemetaan Akun Otomatis:**
   - Di Indonesia, pembayaran QRIS/VA dari m-banking atau top-up e-wallet sering memakai kata *"transfer"* atau *"kirim"* — di Qalta kata `transfer` masuk daftar reject.
   - Qalta juga tidak memetakan `packageName` (mis. `com.bca` → akun `"BCA"`, `com.gojek.app` → akun `"GoPay"`) ke `accountId` tujuan secara otomatis.

---

## 5. Blueprint Implementasi & Penyempurnaan untuk **Trackit**

Untuk mengimplementasikan fitur Auto-Catat Notifikasi yang jauh lebih akurat di **Trackit** (React Native / Expo):

### 5.1 Komponen yang Perlu Dibuat
1. **Expo Local Module (`trackit-bank-notifications`):**
   - `NotificationListenerService` Android dengan `BIND_NOTIFICATION_LISTENER_SERVICE` & `exported="false"`.
   - Abaikan `isOngoing()` dan `Notification.FLAG_GROUP_SUMMARY` (`512`).
   - Filter **anti-OTP / sensitif** wajib dipertahankan di native layer (`\b(otp|pin|kode|code|verification|verifikasi|rahasia|password|cvv)\b`) sebelum teks notifikasi ditulis ke disk.
   - Simpan antrean di `context.getNoBackupFilesDir()/bank-notification-items.json` menggunakan `AtomicFile` (retensi 7 hari, batas maks 100 item).
   - Simpan konfigurasi di `SharedPreferences`: daftar `packages` **dan** mapping opsional `packageName -> defaultAccountId` (mis. `id.co.bri.brimo` → akun `"BRImo"`).
2. **Event Real-time Opsional (Saat App Foreground) + Pull `getState()`:**
   - Selain `getState()` saat fokus (`AppState` / `useFocusEffect`), tambahkan `LocalBroadcastManager` / Expo module event `onNotificationCaptured` bila aplikasi sedang aktif.

### 5.2 Daftar Package Name Populer Bank & E-Wallet Indonesia (Preset UI)
Agar user Trackit tidak bingung mencari di ratusan aplikasi terinstal, tampilkan bagian **"Bank & E-Wallet Terdeteksi"** di paling atas daftar dengan pencocokan package populer berikut (lalu sisanya di bawahnya):
- **Bank:** `com.bca` (BCA mobile), `com.bca.mybca.omni.android` (myBCA), `id.bmri.livin` (Livin' by Mandiri), `id.co.bri.brimo` (BRImo), `src.com.bni` / `id.co.bni.wondr` (BNI / wondr), `com.jago.digitalBanking` (Bank Jago), `id.co.bankbkemobile.digitalbank` (SeaBank), `com.btpn.dc` (Jenius), `com.cimbniaga.octomobile` (OCTO Mobile), `com.bsi.mobile` / `com.bsi.superapp` (BYOND/BSI).
- **E-Wallet & Pay:** `com.gojek.app` / `com.gojek.gopay` (Gojek/GoPay), `ovo.id` (OVO), `id.dana` (DANA), `com.shopeepay.id` / `com.shopee.id` (ShopeePay), `com.linkaja.android` (LinkAja).

*(Tip: Jangan hardcode sebagai filter tertutup — tetap tampilkan daftar lengkap dari `PackageManager.queryIntentActivities` seperti Qalta agar aplikasi bank baru/daerah tetap bisa dicentang user, cukup prioritaskan preset di urutan atas jika terinstal.)*

### 5.3 Pola Regex Bahasa Indonesia untuk `parseBankNotification`
- **Ekstraksi Nominal IDR:**
  ```ts
  const IDR_AMOUNT_REGEX = /(?:Rp\.?\s*|IDR\s*)(\d{1,3}(?:[.\s]\d{3})+|\d+)(?:,\d{1,2})?/gi;
  ```
  - Tangani format Indonesia (`Rp 25.000,00` → hapus `.` ribuan, ganti `,` desimal menjadi `.` jika bukan `,00` → `25000`).
- **Abaikan Angka Saldo:**
  - Skip match angka yang muncul tepat setelah kata `(?:saldo|sisa saldo|balance|tersedia|available)`.
- **Klasifikasi Tipe (`expense` | `income` | `transfer`):**
  - **Expense:** `pembayaran|bayar|qris|transaksi|pembelian|berhasil didebit|terdebit|pemotongan|spent|paid|debited|purchase`
  - **Income:** `dana masuk|uang masuk|transfer masuk|kredit|diterima|top up berhasil|isi saldo|cashback|refund|credited|received`
  - **Tolak / Abaikan:** `gagal|dibatalkan|kadaluarsa|kedaluwarsa|expired|declined|failed|otp|pin|verifikasi|kode|promo|diskon|cashback s\.d|yuk|ajak teman` *(penting: notifikasi promo dari e-wallet/bank di Indonesia sering menyebut angka nominal besar seperti `"Cashback Rp50.000!"` — wajib diblokir dengan keyword promo/iklan!).*
- **Ekstraksi Merchant / Catatan Otomatis:**
  - Tangkap teks setelah `di ` / `ke ` / `pada ` / `merchant ` / `at ` / `to ` (mis. `"Pembayaran QRIS Rp35.000 di KOPI KENANGAN"` → merchant `"KOPI KENANGAN"`), lalu jalankan **`getLatestCategoryHistoryByNote`** dari SQLite untuk mengisi kategori secara otomatis sebelum layar review dibuka.
- **Anti-Duplikat Lintas Fitur:**
  - Simpan `bankNotificationKey` (atau `reference_id` + hash) di tabel `transactions` lokal agar notifikasi yang sama tidak pernah bisa disimpan dua kali, dan beri peringatan jika ada transaksi hasil *Share Bukti QRIS* dengan nominal sama dalam ±5 menit.
