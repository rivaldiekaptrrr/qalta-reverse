# Laporan Reverse Engineering Statis: Qalta (`Qalta.apk`)

> **Metode & Batasan Analisis:**  
> Provider `jadx` (`inspect_android_package`) dan `apktool` (`decode_android_resources`) tidak tersedia karena `REA_JADX_MCP_JAR` dan `apktool` belum terkonfigurasi. Analisis dilakukan secara statis tanpa eksekusi menggunakan REA (`open_binary`, `inspect_artifact`, `extract_artifact`, `identify_flutter_build`), serta inspeksi langsung pada `Qalta_extracted/assets/app.config`, `Qalta_extracted/AndroidManifest.xml`, `Qalta_extracted/classes.dex`, `Qalta_extracted/classes2.dex`, dan `Qalta_extracted/assets/index.android.bundle` (Hermes bytecode v99).

---

## 1. Identitas & Arsitektur Teknis
- **Nama Aplikasi:** Qalta (`com.tokkozhin.qaltaapp`)
- **Versi:** `2.3.1` (`versionCode: 35`)
- **SHA-256 APK:** `d665a7575a0b61cb0de83cdc0a61a8cd55056f084d564058054f7c28fccea2fe` (`39,731,524` bytes)
- **Framework:** **React Native / Expo (SDK 58)** dengan **Expo Router**, **React Compiler**, dan **Hermes Bytecode** (`version 99`, `15.4 MB` pada `assets/index.android.bundle`).
- **Database Lokal:** **SQLite** (`expo-sqlite` + migrasi skema gaya Drizzle).
- **Dukungan Bahasa (14 bahasa):** `en`, `ru`, `es`, `de`, `fr`, `pt`, `uk`, `ja`, `kk`, `ko`, `it`, `pl`, `tr`, `th`.

---

## 2. Daftar Fitur Aplikasi Qalta

### A. Pencatatan Keuangan Inti
1. **Akun & Grup Akun** (`/account`, `/account-group`, `/accounts`; tabel `accounts`, `account_groups`):
   - Pengelolaan banyak rekening/dompet yang dikelompokkan dalam grup akun.
2. **Transaksi & Transfer** (`/transaction`; tabel `transactions`, `transfers`):
   - Pencatatan pemasukan, pengeluaran, serta transfer antar-akun.
   - Mendukung **multi-mata uang & kurs** (*currencies and rates*).
3. **Transaksi Berulang / Langganan** (tabel `repeating_transactions`):
   - Penjadwalan pemasukan/pengeluaran rutin (langganan, gaji, tagihan) beserta pengingat (`/settings/reminders`).
4. **Utang & Piutang (Debts)** (`debtor_expense`, `debtor_income`, `include_debt_transfers_toggled`):
   - Pelacakan uang yang dipinjam/dipinjamkan (*"How are debts counted?"*) dengan opsi menyertakan atau mengecualikan transfer utang dari perhitungan analitik.
5. **Kategori & Ikon Kustom** (tabel `categories`, `custom_icons`):
   - Manajemen kategori transaksi dengan ikon kustom.

### B. Anggaran, Target & Analitik
6. **Anggaran (Budgets)** (`/budget/index`, `/budget/expenses`, `/budgets`; tabel `budgets`, `budget_categories`):
   - Pembuatan anggaran per kategori untuk memantau batas pengeluaran dan sisa anggaran.
7. **Target Keuangan (Goals)** (`/goal`, `/goals`; tabel `goals`):
   - Pelacakan target tabungan/tujuan keuangan.
8. **Analitik & Grafik** (`/analytics/index`, `/analytics/category`):
   - Visualisasi grafik pengeluaran/pemasukan per periode dan per kategori (`HeaderChartTypeButton`), serta ekspor data analitik ke CSV (`HeaderExportCsvButton`).
9. **Mode Privasi (Sembunyikan Total)** (`"How do I hide totals?"`):
   - Opsi menyembunyikan saldo/total nominal di tampilan utama.

### C. Otomasi & Input Pintar (AI / OCR / Suara / Notifikasi Bank)
10. **Input Suara (Voice Commands)** (`/settings/voice-languages`, `expo-speech-recognition`, `RECORD_AUDIO`):
    - Mencatat transaksi, transfer, utang, dan langganan menggunakan perintah suara (mendukung STT bawaan OS maupun *cloud speech recognition* untuk berbagai bahasa).
11. **Pemindaian Struk / Dokumen via Kamera** (`CAMERA`, `expo-image-picker`, `captureReceiptPhoto`, `shouldSplitReceiptIntoItems`):
    - Foto struk belanja atau dokumen untuk diekstrak menjadi transaksi, termasuk fitur memecah struk menjadi beberapa item (*split receipt into items*).
12. **Pendengar Notifikasi Bank Otomatis (Android)** (`expo.modules.qaltabanknotifications.BankNotificationListener`, `BIND_NOTIFICATION_LISTENER_SERVICE`, `/settings/automation`):
    - Membaca notifikasi masuk dari aplikasi perbankan di Android untuk menangkap transaksi secara otomatis.
13. **Share Target (Terima File dari Aplikasi Lain)** (`com.tokkozhin.qaltaapp.ScanShareAlias`, `expo-share-intent`):
    - Bisa menerima kiriman gambar, teks, CSV, Excel, atau PDF langsung dari menu *Share* Android untuk diproses menjadi transaksi.
14. **Integrasi MCP (Model Context Protocol)** (`https://qalta.app/mcp`, `https://qalta.app/oauth/consent`):
    - Dukungan koneksi agen AI eksternal ke data Qalta melalui server MCP resmi Qalta dengan alur otorisasi OAuth.

### D. Kolaborasi, Cloud Sync & Backup
15. **Spaces (Ruang Kerja Lokal & Cloud)** (`/space`, `/space/index`, `/space/join`, `/space/settings`, `/space/share`; tabel `spaces`, `sync_state`, `sync_outbox`, `sync_quarantine`, `sync_apply_guard`):
    - Pemisahan data dalam beberapa *Space* (lokal maupun *cloud*).
    - *Cloud Space* dapat dibagikan/diikuti bersama pengguna lain (`/space/share`, `/space/join`) dengan sinkronisasi *real-time/outbox*.
16. **Backup & Restore Cloud** (`/settings/backup`, `https://www.googleapis.com/auth/drive.appdata`):
    - Cadangan data ke **Google Drive AppData** (dan modal iCloud pada kode lintas-platform).

### E. Impor & Ekspor Data
17. **Impor CSV dari 13 Aplikasi Keuangan Lain** (`/settings/import`, `ImportCsvScreen`):
    - Tersedia *mapper* bawaan untuk migrasi dari: **Qalta**, **CoinKeeper**, **Copilot**, **Finanzguru**, **Monarch**, **Monefy**, **MoneyFlow**, **Money Manager**, **Rocket Money**, **Spendee**, **Wallet**, **YNAB**, dan **Zenmoney**.
18. **Ekspor Data** (`/settings/export`):
    - Ekspor transaksi/laporan (termasuk CSV) dan pengiriman via email (`expo-mail-composer`) atau *system share* (`expo-sharing`).

### F. Widget Layar Utama & Personalisasi
19. **3 Widget Android (Jetpack Glance / `expo-widgets`):**
    - **Qalta Summary** (`HomeSummaryWidgetProvider`): Menampilkan saldo akun saat ini, pemasukan, pengeluaran, dan tombol tambah cepat.
    - **Spending Comparison** (`SpendingComparisonWidgetProvider`): Perbandingan pengeluaran periode berjalan dengan periode sebelumnya.
    - **Budget Widget** (`BudgetWidgetProvider` + `BudgetWidgetConfigurationActivity`): Menampilkan progres, terpakai, dan sisa dari anggaran yang dipilih.
20. **Kustomisasi Tampilan & Panduan** (`/settings/home-buttons`, `/guide/index`, `/guide/[id]`, `ProfileAvatarCoinCanvas`):
    - Pengaturan tombol cepat di beranda, panduan interaktif di dalam aplikasi, serta sistem profil/koin avatar (`coins`).

---

## 3. Backend, Autentikasi & Layanan Pihak Ketiga
- **Backend & Sinkronisasi:** **Supabase** (`https://vxlheojdtnvspecwxkbx.supabase.co`, `supabase-js`, `realtime-js`).
- **Autentikasi:** Google Sign-In (`@react-native-google-signin/google-signin`), Apple Sign-In (`expo-apple-authentication`), dan OAuth Qalta.
- **Langganan / Pembayaran:** **RevenueCat** (`com.revenuecat.purchases`) + Google Play Billing (`com.android.billingclient`).
- **Push Notification:** **Firebase Cloud Messaging** (`expo-notifications`).
- **Telemetri & Crash Reporting:** **Sentry** (termasuk *session replay*) dan **PostHog**.
