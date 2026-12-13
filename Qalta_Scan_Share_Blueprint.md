# Blueprint Teknis: Fitur Scan Struk & Share Bukti (QRIS / Gambar / PDF) — Studi Kasus Qalta APK

Dokumen ini disusun berdasarkan hasil reverse engineering statis terhadap **Qalta (`com.tokkozhin.qaltaapp` v2.3.1, build 35)** menggunakan REA dan analisis langsung terhadap `AndroidManifest.xml`, `assets/app.config`, `classes.dex`, `classes2.dex`, serta `assets/index.android.bundle` (Hermes Bytecode v99).

Tujuan dokumen ini adalah menyediakan **referensi arsitektur dan implementasi lengkap** agar fitur serupa (Scan Struk kamera/galeri + Share langsung bukti pembayaran QRIS/transfer dari m-banking/e-wallet) dapat diimplementasikan dan disempurnakan pada aplikasi **Trackit**.

---

## 1. Gambaran Besar Arsitektur

Qalta **tidak melakukan OCR di perangkat (on-device)** — tidak ada library ML Kit, Tesseract, ataupun ZXing di dalam DEX maupun native `.so`. Seluruh pemahaman visual struk, bukti transfer/QRIS, dokumen PDF, maupun teks diserahkan ke **AI Vision/LLM di backend** melalui Supabase Edge Function (`openai`), sementara klien Android fokus pada:

1. **Menangkap input** dari Kamera, Galeri, File Picker, atau **Android Share Sheet / Open With**.
2. **Menormalisasi & mengompresi media** (`content://` -> cache lokal, PDF -> JPEG atau teks, gambar -> resize & JPEG base64 progresif agar tidak melebihi batas payload).
3. **Mengirim context pengguna** (daftar akun, mata uang, kategori, format tanggal) bersama payload media ke Edge Function.
4. **Post-processing cerdas di lokal** (mencocokkan merchant dengan histori kategori di SQLite, resolusi mata uang) sebelum user menekan **Simpan**.

```mermaid
flowchart TD
    A["Input Sumber"] --> A1["Kamera (VisionCamera)"]
    A --> A2["Galeri / Cropper"]
    A --> A3["Share Sheet Android (ScanShareAlias / ACTION_SEND)"]
    A --> A4["Open With (ACTION_VIEW: PDF / CSV / Image)"]

    A3 --> B["useShareIntent + useSharedFileScan"]
    A4 --> B
    B --> C{"Tipe Share?"}
    C -- "Teks polos" --> D["processSharedText -> generate('voice' / 'shared_text')"]
    C -- "File / Media" --> E["ensureReadableScanFileUri (copy content:// ke cache)"]

    E --> F["getScanFileKind"]
    F -- "unsupported" --> F1["Alert: Format tidak didukung"]
    F -- "document (CSV/TXT/Excel)" --> G["extractDocumentText -> normalizeDocumentScanText"]
    F -- "pdf" --> H{"Platform?"}
    H -- "Android" --> H1["PDFTextExtractor.renderPagesAsync -> JPEG"]
    H -- "iOS" --> H2["PDFTextExtractor.extractTextAsync -> Teks"]
    H1 --> I
    H2 --> G

    A1 --> I["tryPrepareImageForVision"]
    A2 --> I
    F -- "image/*" --> I

    I --> J["prepareAttempt Loop: ImageManipulator resize + JPEG compress + base64"]
    J --> K["useHomeStore.generate(payload, mode)"]
    G --> K
    D --> K

    K --> L["Cek Kuota/Pro & Context Akun/Kategori"]
    L --> M["supabase.functions.invoke('openai', { body, headers: Bearer, signal })"]
    M --> N["applyCategoryHistoryToScannedTransactions (SQLite)"]
    N --> O["resolveGeneratedTransactionCurrencies"]
    O --> P["GeneratedTransactions Sheet (Preview, Edit, Retry, Split/Single)"]
    P --> Q["persistGeneratedTransactions -> SQLite + sync_outbox"]
```

---

## 2. Mekanisme Share Bukti QRIS / File dari Aplikasi Lain (Android Share Target)

Saat pengguna selesai membayar QRIS di GoPay, OVO, DANA, ShopeePay, BCA mobile, Livin' by Mandiri, atau BRImo lalu menekan tombol **Bagikan (Share)** pada gambar bukti transaksi, aplikasi target muncul di Share Sheet Android berkat deklarasi `intent-filter` di `AndroidManifest.xml`.

### 2.1 Konfigurasi `AndroidManifest.xml`
Qalta memakai dua mekanisme sekaligus (dihasilkan oleh plugin `expo-share-intent`, `./scripts/with-share-target.plugin.js`, dan `./scripts/with-android-file-view-filters.plugin.js`):

1. **`MainActivity` (`launchMode="singleTask"`)** memiliki:
   - `ACTION_VIEW` untuk deep link scheme (`qalta://`, `exp+qalta://`)
   - `ACTION_VIEW` (*Open With*) untuk: `image/*`, `application/pdf`, `text/plain`, `text/csv`, `text/comma-separated-values`, `text/tab-separated-values`, `application/csv`, `application/vnd.ms-excel`, `text/*`
   - `ACTION_SEND` untuk menerima kiriman langsung dari Share Sheet aplikasi lain (`image/*`, `text/*`, `application/pdf`, `text/csv`, `application/vnd.ms-excel`, dll.)
2. **`<activity-alias>` khusus bernama `ScanShareAlias`**:
   - `android:name="com.tokkozhin.qaltaapp.ScanShareAlias"`
   - `android:targetActivity="com.tokkozhin.qaltaapp.MainActivity"`
   - `android:exported="true"`
   - Memiliki `intent-filter` `android.intent.action.SEND` + `android.intent.category.DEFAULT` untuk semua MIME type di atas.
   - **Mengapa pakai `activity-alias`?** Agar di Android Share Sheet muncul entri khusus dengan label/ikon tersendiri (mis. *"Scan with Trackit"*) tanpa memisahkan `MainActivity`, sekaligus menjaga `launchMode="singleTask"` agar app tidak membuka instance ganda saat sedang aktif di background.

### 2.2 Siklus Hidup Listener di JavaScript (`useShareIntent` & `useSharedFileScan`)
Di lapisan React Native:
1. **`ShareIntentProvider`** membungkus root app (`_layout`).
2. **`useShareIntent`** (dari `expo-share-intent`):
   - Memantau `AppState` (`active` -> refresh intent yang masuk; `to-background` -> reset intent lama agar tidak terproses ulang).
   - Memantau `useLinkingURL()` saat app dibuka dari `ACTION_VIEW` atau deep link.
   - `parseShareIntent()` menormalkan data intent mentah Android menjadi objek seragam:
     - `type`: `'file' | 'media' | 'weburl' | 'text'`
     - `files`: array `{ path/uri, mimeType, fileName/name }`
     - `text`: teks kiriman (misalnya share rincian transfer berupa teks/WhatsApp)
     - `webUrl`: URL jika ada
3. **`useSharedFileScan`** (ditempatkan di root layout/home):
   - Menjaga agar tidak terjadi double-trigger memakai `useRef` + `setSharedFileScanActive(true/false)`.
   - Memastikan navigasi kembali ke Home sebelum membuka hasil (`ensureHomeForSharedScan` / `dismissToHomeForSharedScan`).
   - Memanggil `resetShareIntent()` segera setelah intent diambil agar rotasi layar atau remount tidak mengulangi scan.

---

## 3. Pipeline Pra-Pemrosesan File & Gambar

Sebelum data dikirim ke AI, Qalta menjalankan pipeline pembersihan lokal yang sangat rapi:

### 3.1 Menyalin `content://` URI ke Cache Lokal (`ensureReadableScanFileUri`)
File yang dibagikan dari aplikasi lain di Android (termasuk screenshot QRIS dari galeri atau aplikasi bank) hampir selalu berupa **`content://...` URI** dengan izin baca sementara.
- `normalizeImageUri(uri)`: jika path diawali `/`, tambahkan prefix `file://`.
- `sanitizeFileName(name)`: bersihkan karakter ilegal menjadi `_`, potong maksimal **80 karakter**, lalu beri prefix `shared-${Date.now()}-`.
- Salin file ke direktori cache lokal (`Paths.cache` via `expo-file-system` `File.copy()`) sebelum memanggil `resetShareIntent()`. Jika file sudah ada di cache, hapus dulu (`exists` -> `delete`).
- *Kenapa wajib?* Begitu intent di-reset atau activity berganti fokus, grant permission `content://` sementara dari OS bisa dicabut. Menyalin ke cache menjamin file tetap aman dibaca selama proses resize/retry.

### 3.2 Klasifikasi Jenis File (`getScanFileKind`)
Menggabungkan pemeriksaan `mimeType.toLowerCase()`, `name`, dan `uri`:
- **`'image'`**: `mimeType.startsWith('image/')` atau ekstensi gambar (`.jpg`, `.jpeg`, `.png`, `.webp`, `.heic`, `.heif`).
- **`'pdf'`**: `mimeType` atau nama file mengandung `'pdf'` / `'.pdf'`.
- **`'document'`**: `mimeType.startsWith('text/')` atau format spreadsheet/CSV (`csv`, `comma-separated`, `tab-separated`, `delimited-values`, `application/vnd.ms-excel`, `application/excel`).
- **`'unsupported'`**: Menampilkan alert `camera.share_unsupported`.

### 3.3 Strategi PDF Lintas Platform (`PDFTextExtractor`)
Qalta memiliki modul native khusus bernama **`PDFTextExtractor`** (`pdf-text-extractor`):
- **Android (`isPageRenderingAvailable`):** Memakai `android.graphics.pdf.PdfRenderer` via `renderPagesAsync` untuk **merender halaman PDF menjadi gambar JPEG** (`document.jpg`, `image/jpeg`), lalu memasukkannya ke pipeline **AI Vision (`tryPrepareImageForVision`)**.
  - *Insight penting untuk Trackit:* Mutasi rekening / bukti transaksi QRIS dalam bentuk PDF dari bank Indonesia sering berupa PDF bergambar atau tabel multi-kolom yang berantakan jika diekstrak sebagai raw text. Merender PDF ke gambar (atau mengekstrak teks bila murni teks) membuat akurasi AI jauh lebih tinggi.
- **iOS (`isAvailable`):** Mengekstrak teks PDF via `extractTextAsync`, menormalkannya (`normalizeDocumentScanText`), lalu memproses sebagai prompt teks (`document`).

### 3.4 Validasi & Normalisasi Dokumen Teks (`extractDocumentText`)
- Membaca file teks dengan `new File(uri).text()`, lalu `trim()` dan `normalizeDocumentScanText()` (merapikan whitespace/baris kosong berlebih).
- Memvalidasi panjang teks:
  - Minimum: **`MIN_GENERATION_PROMPT_LENGTH = 5`** karakter. Jika kosong -> alert `camera.extract_text_not_found`.
  - Maksimum: **`MAX_DOCUMENT_PROMPT_LENGTH = 30000`** karakter. Jika melebihi -> alert `camera.document_too_long_title` / `camera.document_too_long_message`.

### 3.5 Kompresi & Resize Gambar Progresif untuk AI Vision (`prepareImageForVision` & `prepareAttempt`)
Ini adalah salah satu bagian terpenting agar fitur Scan Struk / Bukti QRIS **cepat, hemat token AI Vision, dan tidak gagal HTTP 413 Payload Too Large**:
- Menggunakan `expo-image-manipulator` (`ImageManipulator.manipulate(uri).resize(action).renderAsync().saveAsync({ compress, format: SaveFormat.JPEG, base64: true })`).
- `getResizeAction(dimensions, maxSide)`:
  - Menghitung sisi terpanjang `Math.max(width, height)`.
  - Jika lebih besar dari `maxSide`, resize proporsional (hanya set `width: maxSide` atau `height: maxSide` sesuai orientasi agar aspect ratio terjaga).
- **Mekanisme Retry Progresif (`prepareAttempt`)**:
  - Melakukan iterasi pada daftar kombinasi `(maxSide, compress)` secara bertahap (dari resolusi/kualitas tinggi ke lebih rendah).
  - Setelah setiap render JPEG, memeriksa `result.base64.length`.
  - Jika `base64.length` masih melebihi batas payload maksimum, otomatis turun ke preset `maxSide` & `compress` yang lebih kecil tanpa melempar error ke user.
  - Baru melempar `"Prepared image exceeds maximum payload size"` jika semua preset gagal.
- Output yang dikirim ke backend: `{ base64, mediaType: 'image/jpeg', width, height }`.

---

## 4. Kamera, Galeri & Dual Scan Mode

### 4.1 Capture Kamera & Galeri
- **Kamera In-App (`CameraPreview`, `CaptureButton`)**:
  - Menggunakan **`react-native-vision-camera` v5 (Nitro Camera)** dengan `useCameraDevice`, `useCameraPermissions`, `usePhotoOutput`.
  - Mendukung flash/torch (`hasFlash`, `'on' | 'off'`).
  - `captureReceiptPhoto()` mengambil foto, membaca dimensi `width`/`height`, lalu langsung memanggil **`photo.dispose()`** setelah selesai agar buffer kamera native tidak bocor (penting di Android kelas menengah!).
  - Selama proses berjalan, menampilkan `ProcessingOverlay` (animasi garis scan vertikal `scanBar` menggunakan `LinearGradient` + `EaseView`).
- **Pilih dari Galeri & Crop**:
  - Menggunakan `expo-image-picker` (`launchImageLibraryAsync({ mediaTypes, allowsEditing, quality })`) yang terintegrasi dengan `com.canhub.cropper.CropImageActivity` / `ExpoCropImageActivity` sehingga user bisa memotong bagian struk yang relevan sebelum dianalisis.

### 4.2 Dua Mode Scan (`ModeToggler` / `getScanModeButtons`)
Di layar kamera ada toggle mode yang disimpan ke store (`shouldSplitReceiptIntoItems`):
1. **`'image'` (`single_transaction`) — Mode Default:**
   - Cocok untuk **bukti QRIS, struk parkir, transfer m-banking, atau struk belanja yang ingin dicatat sebagai 1 total pengeluaran**.
   - Menghasilkan 1 transaksi (total akhir setelah pajak/diskon/biaya admin).
2. **`'image_split'` (`line_items`) — Mode Pecah Item:**
   - Cocok untuk struk supermarket/restoran panjang jika user ingin setiap baris item dicatat sebagai transaksi terpisah (mis. *Groceries*, *Snacks*, *Household*).

---

## 5. Integrasi Backend AI & Kontrak Request/Response

### 5.1 Pemanggilan Endpoint
Klien memakai Supabase Edge Function bernama **`openai`**:
```ts
supabase.functions.invoke('openai', {
  body: { ... },
  headers: {
    Authorization: `Bearer ${session.access_token}`,
  },
  signal: abortController.signal, // dari withGenerationDeadline
})
```
- Wajib memiliki sesi autentikasi aktif (`requireAuthSession()`).
- Dilindungi **`withGenerationDeadline`** (Promise race dengan `AbortController` timeout agar UI tidak menggantung jika koneksi lambat).
- Dilindungi lock `isGenerating` di `useHomeStore` agar tidak terjadi request ganda.

### 5.2 Konteks yang Dikirim Client ke AI
Dalam `generateTransactions` (`func[55044]`), sebelum memanggil Edge Function, app mengumpulkan konteks lokal agar AI bisa langsung memetakan akun & kategori dengan ID asli milik user:
- **`mode`**: `'image' | 'image_split' | 'document' | 'shared_text' | 'voice'`
- **`image`** (jika mode gambar/PDF Android): `{ base64, mediaType: 'image/jpeg', width, height }`
- **Prompt / teks** (jika `document` / `shared_text`) atau **`audio`** (`{ base64, mediaType }`, `languages`)
- **Konteks Akun (`getGenerationAccountContext` + `serializeAccountsForPrompt`)**:
  - `selectedAccount` (akun aktif di layar Home, termasuk `id` dan `currencyCode`)
  - Daftar seluruh `accounts` & `debtAccounts` (ID, nama, tipe/kind, mata uang)
- **Konteks Kategori**:
  - Daftar `CategoryType.EXPENSE` dan `CategoryType.INCOME` milik user
- **Konteks Waktu & Bahasa**:
  - `now.toISOString()`, `DateService.getDateFormat()`, `DateService.getWeekdayName()`, serta enum `TransactionInterval` (jika struk/teks mengindikasikan langganan berulang).

### 5.3 Format Response & Error Handling
- **Response sukses (`data`)**:
  - `data.result` / `data.transactions`: array hasil ekstraksi transaksi/transfer.
  - `data.counts`: jumlah pemakaian kuota terbaru (`total_image_requests`, `total_document_requests`, `total_voice_requests`) untuk disinkronkan ke `useUserStore`.
  - `data.transcript`: transkrip teks (khusus mode suara).
- **Penanganan Error Terstruktur** (`FunctionsFetchError`, `FunctionsHttpError`):
  - `DAILY_LIMIT_REACHED` / `TOTAL_LIMIT_REACHED` -> diproses oleh `handleAiServerLimit` (membuka paywall atau menampilkan alert *subscription sync issue* jika user berstatus Pro secara lokal).
  - `PROMPT_TOO_LONG` -> alert dokumen terlalu panjang.
  - `TRANSCRIPTION_TIMEOUT` / `408` / `504` -> status `'timeout'` (tampilkan tombol retry).
  - `401` / `'Unauthorized'` -> sesi tidak valid.
  - `'unreadable_amount'` / `'empty'` -> menampilkan layar pemulihan `receiptRecovery` dengan pilihan **"Try another photo"** (`camera.receipt_try_another_photo`) atau **"Enter manually"** (`camera.receipt_enter_manually`).

---

## 6. Post-Processing Cerdas & Layar Review (`GeneratedTransactions`)

Setelah response diterima dari AI, Qalta **tidak langsung menulis ke database**. Ada 3 tahap penting sebelum ditampilkan ke user:

1. **Pencocokan Histori Kategori Lokal (`applyCategoryHistoryToScannedTransactions`):**
   - Memanggil `getLatestCategoryHistoryByNote(...)` di SQLite lokal.
   - Jika merchant/deskripsi di struk atau bukti QRIS pernah dicatat sebelumnya oleh user (mis. `"INDOMARET"` atau `"KOPI KENANGAN"`), Qalta menimpa/melengkapi `categoryId` dengan kategori terakhir yang dipakai user untuk merchant tersebut. Ini membuat akurasi kategorisasi terasa "hafal kebiasaan user" tanpa perlu melatih ulang model AI.
2. **Resolusi Mata Uang (`resolveGeneratedTransactionCurrencies`):**
   - Memastikan mata uang hasil scan valid (`CurrencyCode`) dan sesuai dengan akun tujuan (`accountId`), atau menghitung konversi jika mata uang di struk berbeda dengan mata uang akun.
3. **Preview & Edit Sheet (`GeneratedTransactions`):**
   - Menampilkan thumbnail sumber (`imageReceiptUri` / `documentUri` / `sharedText`) melalui `GeneratedTransactionsSourceHeader`.
   - Menampilkan ringkasan total (`GeneratedTransactionsSummary`) dan daftar item yang bisa diedit atau dihapus satu per satu (`deleteFromGeneratedResult`).
   - Tersedia tombol **Retry** (`retryImageGeneration`) jika hasil kurang tepat.
   - Saat user menekan **Simpan** (`persistGeneratedTransactions`):
     - Cek kuota transaksi (`ensureTransactionQuota`).
     - Simpan ke tabel `transactions` / `transfers` di SQLite dengan penanda asal (`origin`: `'scanned_receipt_transactions'`, `'scanned_document_transactions'`, `'history_origin_scan'`).
     - Masukkan ke `sync_outbox` untuk sinkronisasi cloud (jika memakai Cloud Space).

---

## 7. Panduan Implementasi untuk Aplikasi **Trackit**

Berikut blueprint praktis jika ingin meniru dan menyempurnakan fitur ini di **Trackit** (khususnya untuk konteks pembayaran di Indonesia seperti **QRIS, VA, E-Wallet, dan Struk Kasir**):

### 7.1 Checklist Komponen yang Perlu Dibangun
| Lapisan | Komponen / Library Rekomendasi | Tugas Utama |
|---|---|---|
| **Android Manifest** | `expo-share-intent` + custom config plugin `activity-alias` | Daftarkan `ACTION_SEND` & `ACTION_VIEW` untuk `image/*`, `application/pdf`, `text/*` pada `ScanShareAlias` yang mengarah ke `MainActivity` (`singleTask`). |
| **Kamera & Galeri** | `react-native-vision-camera` (atau `expo-camera`) + `expo-image-picker` | Capture cepat + `dispose()` buffer foto, plus cropper opsional dari galeri. |
| **PDF Handling** | `PdfRenderer` native Android (atau `react-native-pdf-thumbnail` / `pdf-text-extractor`) | Render halaman PDF (1–3 halaman pertama) ke JPEG untuk dikirim ke AI Vision; fallback ke teks jika dokumen CSV/TXT. |
| **Image Prep** | `expo-image-manipulator` + `expo-file-system` | Copy `content://` ke `cacheDirectory`, lalu resize + compress JPEG progresif hingga `base64.length` aman. |
| **Backend AI** | Supabase Edge Function / API Backend (Gemini Flash / GPT-4o-mini Vision dengan **Structured Output / JSON Schema**) | Ekstrak transaksi dari gambar struk/QRIS dengan konteks akun & kategori user. |
| **Post-Processing** | Query SQLite lokal (`merchant/note -> last categoryId`) | Auto-assign kategori berdasarkan riwayat user sendiri + deteksi duplikat (mis. cek nominal & timestamp berdekatan). |
| **Review UI** | Bottom Sheet / Modal Review | Tampilkan preview gambar, mode *Single vs Split Items*, editable amount/category/account/date, dan tombol *Retry*. |

### 7.2 Detail Teknis Wajib untuk Konteks QRIS & Pembayaran Indonesia
Agar Trackit **lebih unggul** dari Qalta untuk user Indonesia:
1. **Prompt & Schema AI Vision Khusus Bukti QRIS / M-Banking Indonesia:**
   - Pada bukti QRIS (GoPay, OVO, DANA, ShopeePay, BCA, Mandiri, BRI, BNI, Jago, SeaBank), sering tertulis **Nama Merchant (NMID)**, **Nominal**, **Biaya Admin / Tip** (jika ada), **Tanggal & Jam**, **Metode/Sumber Dana** (mis. *"Sumber Dana: BCA"* atau *"Bayar dengan GoPay"*), dan **ID Referensi**.
   - Instruksikan AI Vision untuk:
     - Membedakan **Nominal Transaksi**, **Biaya Admin**, dan **Total Bayar** (pada mode `single_transaction`, gunakan Total Bayar atau pecah fee jika user mengaktifkan opsi).
     - Mengabaikan angka **NMID / No. Referensi / Kode QR** agar tidak salah terbaca sebagai nominal rupiah.
     - Mengenali format angka Indonesia (`Rp 25.000` atau `Rp25.000,00` -> `25000`, bukan `25`).
     - Mencocokkan nama bank/e-wallet pengirim di screenshot QRIS ke `accountId` milik user (mis. screenshot dari BCA mobile otomatis memilih akun `"BCA"` di Trackit!).
2. **Deteksi Duplikasi dengan Bank Notification Listener (Opsional):**
   - Jika Trackit juga memiliki `NotificationListenerService` seperti Qalta, simpan `reference_id` atau cek transaksi dalam rentang ±5 menit dengan nominal sama agar saat user melakukan *Share Bukti QRIS* setelah notifikasi masuk, aplikasi bisa memberi peringatan potensi duplikat.
3. **Batas Ukuran & Kualitas Gambar Struk Panjang / QRIS:**
   - Gunakan preset kompresi bertahap mirip pola `prepareAttempt`:
     - Attempt 1: `maxSide = 1600`, `compress = 0.8` (JPEG)
     - Attempt 2: `maxSide = 1280`, `compress = 0.7`
     - Attempt 3: `maxSide = 1024`, `compress = 0.6`
     - Batas aman `base64.length`: mis. `<= 2_500_000` karakter (~1.8 MB biner) agar selalu cepat di jaringan seluler dan di bawah limit Edge Function (2–6 MB).
4. **Skema JSON Response yang Disarankan dari Backend AI:**
   ```json
   {
     "status": "ok | unreadable_amount | not_a_receipt",
     "confidence": 0.95,
     "detected_source_app": "BCA mobile | GoPay | OVO | DANA | QRIS",
     "transactions": [
       {
         "kind": "expense | income | transfer",
         "amount": 35000,
         "currency": "IDR",
         "merchant": "Kopi Kenangan",
         "note": "Kopi Kenangan - QRIS",
         "date": "2026-12-13T17:10:00+07:00",
         "suggested_account_id": "acc_bca",
         "suggested_category_id": "cat_coffee",
         "reference_id": "1234567890"
       }
     ]
   }
   ```
5. **Alur UX untuk Share Intent (`ScanShareAlias`):**
   - **Langkah 1:** User tap *Share* di aplikasi GoPay/BCA -> pilih **Trackit (Scan Bukti)**.
   - **Langkah 2:** `useSharedFileScan` menyalin `content://` ke `Paths.cache` -> tampilkan `GlobalLoader` (*"Menyiapkan bukti pembayaran..."*).
   - **Langkah 3:** Resize & compress ke JPEG base64 -> kirim ke Edge Function dengan `AbortController` timeout (mis. 25–30 detik).
   - **Langkah 4:** Jalankan `applyCategoryHistoryToScannedTransactions` di SQLite lokal -> buka sheet konfirmasi transaksi dengan akun & kategori sudah terisi otomatis.
   - **Langkah 5:** User tap **Simpan** -> simpan ke SQLite + reset share intent.
