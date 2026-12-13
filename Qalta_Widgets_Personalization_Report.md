# Laporan Analisis & Blueprint: Widget Layar Utama & Personalisasi — Qalta APK

Dokumen ini membahas arsitektur dan detail teknis **Home Screen Widgets (`expo-widgets` + Jetpack Glance)** serta seluruh fitur **Personalisasi** pada **Qalta (`com.tokkozhin.qaltaapp` v2.3.1, build 35)** berdasarkan analisis statis terhadap [AndroidManifest_decoded.xml](file:///c:/Rivaldi/qalta-reverse/analysis/AndroidManifest_decoded.xml), [app.config](file:///c:/Rivaldi/qalta-reverse/Qalta_extracted/assets/app.config), [expo_widgets_layout_registry.json](file:///c:/Rivaldi/qalta-reverse/Qalta_extracted/res/raw/expo_widgets_layout_registry.json), `classes.dex` / `classes2.dex`, dan [index.android.bundle](file:///c:/Rivaldi/qalta-reverse/Qalta_extracted/assets/index.android.bundle).

---

## Bagian I — Widget Layar Utama (Android Home Screen Widgets)

### 1.1 Teknologi & Arsitektur (`expo-widgets` + Jetpack Glance)
Qalta membangun 3 widget Android menggunakan **`expo-widgets`** yang berjalan di atas **Jetpack Glance** (`androidx.glance.appwidget.GlanceRemoteViewsService`, `ActionTrampolineActivity`) dan **Hermes Runtime terisolasi** (`expo.modules.widgets.jni.WidgetsHermesRuntime`):

- Setiap widget memiliki layout JSX statis yang disimpan dalam [expo_widgets_layout_registry.json](file:///c:/Rivaldi/qalta-reverse/Qalta_extracted/res/raw/expo_widgets_layout_registry.json) sebagai string fungsi `function(props, env) { ... }`.
- Saat data berubah di aplikasi utama (akun, transaksi, budget, periode, mata uang, pengaturan tombol, atau mode sembunyi saldo `HIDDEN_AMOUNT_MASK`), komponen sinkronisasi di React Native menghitung ulang `props`, merender aset grafik/ikon yang kompleks ke **PNG lokal**, lalu memanggil **`updateSnapshot(...)`** (`func[36720]`) ke native Glance provider.

```mermaid
flowchart LR
    DB["SQLite + Zustand Stores<br/>(Transaksi, Budget, Insight, HomeButtons)"] --> Sync["Sync Components di App<br/>HomeSummaryWidgetSync<br/>SpendingComparisonWidgetSync<br/>BudgetWidgetSync"]
    Sync --> Skia["Offscreen Skia PNG Capture<br/>(renderAndroidSpendingChart &<br/>BudgetWidgetIconCapture -> Paths.cache/widgets)"]
    Sync --> Props["updateSnapshot(props)"]
    Skia --> Props
    Props --> Glance["Jetpack Glance + WidgetsHermesRuntime<br/>(expo_widgets_layout_registry.json)"]
    Glance --> W1["HomeSummaryWidgetProvider"]
    Glance --> W2["SpendingComparisonWidgetProvider"]
    Glance --> W3["BudgetWidgetProvider<br/>(+ BudgetWidgetConfigurationActivity)"]
    W1 & W2 & W3 -- "Tap Action" --> DeepLink["Deep Links (qalta://...)"]
```

---

### 1.2 Daftar 3 Widget & Spesifikasinya

#### 1. `HomeSummaryWidget` (`HomeSummaryWidgetProvider`)
- **Ukuran (`app.config`):** `minWidth: 160`, `minHeight: 180` (`2×3` sel), `resizeMode: "none"`.
- **Tampilan & Props (`HomeSummaryWidgetSync` `func[36654]`):**
  - Bagian atas (tap target `qalta://?from=widget`): menampilkan `accountName`, `periodLabel`, `balanceValue` (`26sp bold`, diformat ringkas oleh `formatWidgetCompactAmount` `func[36674]` dengan sufiks `K`, `M`, `B`), serta baris expense (`expenseValue`, warna `#FF6900` light / `#FF8904` dark, ikon vektor `qalta_widget_expense`) dan opsional income (`showIncomeBreakdown`, `incomeValue`, warna `#10B981`, ikon `qalta_widget_income`).
  - Mematuhi mode privasi **`HIDDEN_AMOUNT_MASK`** jika saldo sedang disembunyikan di aplikasi.
  - Bagian bawah: **3 tombol aksi cepat** yang disusun dinamis oleh `getHomeSummaryWidgetActionSlots` (`func[36721]`) mengikuti preferensi `homeAddButtons`:
    - Tombol `primary` berukuran `44×44` (`cornerRadius: 22`), tombol samping `36×36` (`cornerRadius: 18`).
    - Ikon memetakan `"viewfinder" -> qalta_menu_scan`, `"plus" -> qalta_menu_add`, `"mic" -> qalta_menu_microphone`.
    - Deep link target: `qalta://transaction?from=widget`, `qalta://camera?from=widget`, dan `qalta://?voice=start&from=widget`.

#### 2. `SpendingComparisonWidget` (`SpendingComparisonWidgetProvider`)
- **Ukuran (`app.config`):** `minWidth: 160`, `minHeight: 180` (`2×3` sel), `resizeMode: "none"`.
- **Tampilan & Props (`SpendingComparisonWidgetSync` `func[36722]`):**
  - Tap target: `qalta://insights?from=widget`.
  - Menampilkan `scopeName`, `periodLabel`, total pengeluaran periode berjalan (`currentValue`), perbandingan periode sebelumnya (`previousValue`), atau `emptyLabel` jika belum ada data.
  - **Trik Rendering Grafik di Widget Android:** Karena Jetpack Glance tidak mendukung Canvas/Skia langsung di layout widget, **`renderAndroidSpendingChart`** (`func[36777]`) merender grafik garis perbandingan + proyeksi (`buildHybridSpendingForecast`) menjadi 2 file gambar PNG (`chartUriLight` dan `chartUriDark`) di direktori cache `widgetsDirectory`, lalu menampilkannya di bawah teks lewat `<Image source={{uri: chartUri}} contentScale="fit" />` dengan aspek rasio `384/216`.

#### 3. `BudgetWidget` (`BudgetWidgetProvider`)
- **Ukuran (`app.config`):** `minWidth: 180`, `minHeight: 180` (`3×3` sel), `resizeMode: "none"`.
- **Konfigurasi Per-Widget (`BudgetWidgetConfigurationActivity`):**
  - Terdaftar di [AndroidManifest_decoded.xml](file:///c:/Rivaldi/qalta-reverse/analysis/AndroidManifest_decoded.xml#L287-L292) dengan `ACTION_APPWIDGET_CONFIGURE` (dibuat lewat plugin `./scripts/with-android-budget-widget.plugin.js`).
  - Saat user meletakkan atau mengedit widget, `BudgetWidgetConfigurationActivity` (`classes.dex`) membaca daftar `budgets` yang dikirim `buildBudgetWidgetOptions` (`func[36814]`), menampilkan `ListView` native Android berisi opsi `"name · periodLabel"`, lalu menyimpan `{ "budget": selectedId }` ke `AppWidgetManager` options (`"expo.widgets.configuration"`).
- **Tampilan & Props (`BudgetWidgetSync` `func[36782]`, `buildBudgetWidgetProps` `func[36815]`):**
  - Tap target: `budget.link` atau `qalta://budgets?from=widget`.
  - Memilih budget berdasarkan `env.configuration?.budget` (fallback ke `budgets[0]`).
  - Menampilkan kotak ikon `36×36` (`iconBgLight`/`iconBgDark`) berisi ikon kategori versi PNG (`iconUriLight`/`iconUriDark`), `budget.name`, `budget.periodLabel`, `budget.amountLabel`, `budget.amountValue` (`21sp bold`), persentase (`percentLabel amountCaption`), serta `<LinearProgressIndicator>` (berwarna oranye/merah `expense` jika `isOverBudget`).
  - **Trik Rendering Ikon (`BudgetWidgetIconCapture` `func[36826]`):** Ikon Lucide / Custom Icon dirender terlebih dahulu ke PNG (`budget-widget-<version>.png`) di `widgetsDirectory` untuk tema `light` dan `dark` (dengan cache versioning via `getBudgetWidgetIconVersion` `func[36809]`).

---

## Bagian II — Fitur Personalisasi

Dari `SettingsScreen` (`func[35217]`) dan modul terkait di [index.android.bundle](file:///c:/Rivaldi/qalta-reverse/Qalta_extracted/assets/index.android.bundle), Qalta menyediakan 6 lapisan personalisasi utama:

### 2.1 Kustomisasi Tombol Tambah di Home & Widget (`homeAddButtons`)
- **Route & Layar:** `/settings/home-buttons` (`./(app)/settings/home-buttons.tsx`).
- **Opsi yang disimpan di store (`partialize` `func[11187]`):**
  - **`primary`:** `'manual' | 'scan' | 'voice'` (`settings.home_add_buttons.primary_manual`, `primary_scan`, `primary_voice`) — menentukan tombol utama berukuran paling besar di tengah/kanan layar Home (`AddButtons`) dan tombol tengah `44×44` di `HomeSummaryWidget`.
  - **`showScan`:** `boolean` (`settings.home_add_buttons.show_scan`) — tampilkan/sembunyikan tombol Scan Struk.
  - **`showVoice`:** `boolean` (`settings.home_add_buttons.show_voice`) — tampilkan/sembunyikan tombol Input Suara.

### 2.2 Tema, Bahasa, & Preferensi Tampilan Angka (`SettingsScreen` `func[35217]`)
- **Bagian General (`settings.sections.general`):**
  - **Tema (`ThemeField`):** `light`, `dark`, `system` (menggunakan `Uniwind` / `setTheme` `func[13571]` + `accentColor` `func[52616]`).
  - **Bahasa Antarmuka (`InterfaceLanguageField`):** mendukung **14 bahasa** (`en`, `ru`, `es`, `de`, `fr`, `pt`, `uk`, `ja`, `kk`, `ko`, `it`, `pl`, `tr`, `th`) beserta penerjemahan kategori default (`translateCategoriesForLanguage`).
  - **Bahasa Suara (`VoiceLanguagesField`):** memilih bahasa input suara di `/settings/voice-languages`.
  - **Hari Pertama Minggu (`FirstDayOfWeekField`)**, **Pengingat Transaksi (`TransactionRemindersField`)**, **Haptics (`HapticsField`)**, dan **Mata Uang Utama (`MainCurrencyField`)**.
- **Bagian Personalization (`settings.sections.personalization`):**
  - `HomeButtonsField`: pengaturan tombol Home & Widget.
  - `AlwaysShowIncomesField`: selalu tampilkan rincian pemasukan (memengaruhi tampilan Home & `showIncomeBreakdown` di `HomeSummaryWidget`).
  - `RoundTotalsField`: pembulatan angka total (`withRound`).
  - `IncludeTransfersField`, `IncludeAdjustmentsField`, `IncludeDebtTransfersField`: kontrol apakah transfer, penyesuaian saldo, dan transfer hutang ikut dihitung dalam total ringkasan/analitik.

### 2.3 Kustomisasi Simbol Mata Uang (`customCurrencySymbols`)
- Tersimpan sebagai peta `customCurrencySymbols` di store (`func[39506] setCustomCurrencySymbol`, `CurrencySymbolEditor` `func[47603]`, `StepCurrencySymbol` `func[47602]`).
- Di daftar mata uang (saat onboarding maupun di Settings), user dapat **menekan dan menahan (long-press)** baris mata uang apa saja (*"Press and hold any currency to replace its symbol with your own"*) untuk mengganti simbolnya (mis. mengubah `"IDR"` / `"Rp"` sesuai selera) atau mengosongkannya untuk kembali ke default.

### 2.4 Pembuat Ikon Kategori Kustom (`CustomIconPrototype` + `renderCustomIconPng`)
Qalta memiliki editor ikon kategori kustom lengkap di aplikasi:
- User memilih gambar dari galeri (`imageUri`), lalu membukanya di **`CustomIconPrototype`** (`func[37793]`):
  - **Gestur Crop & Presisi (`useCustomIconCrop` `func[37841]`):** mendukung geser/pinch/snap (`snapIconTransform`) dengan garis bantu (`CustomIconGuides`, `CustomIconGuideLine`) dan pilihan bentuk mask (`circle` / `square`).
  - **Toolbar Pengaturan (`CustomIconToolbar`):** pengatur `threshold`, `levels` (`DEFAULT_LEVELS`), dan mode `lightForeground`.
- **Render & Penyimpanan (`renderCustomIconPng` `func[36827]`):**
  - Menggunakan **`@shopify/react-native-skia`** (`Skia.Image.MakeImageFromEncoded`, `Skia.Surface.Make`, `ColorFilter.MakeBlend(..., BlendMode.SrcIn)`, `makeImageSnapshot()`, `encodeToBase64(ImageFormat.PNG)`).
  - Hasil PNG base64 disimpan ke tabel SQLite **`custom_icons`** (`image_base64`) melalui `createCustomIcon` (`func[29167]`) dan **ikut disinkronkan** ke Cloud Space lewat `space_cloud` (`custom_icons_pull_cursor`).

### 2.5 Avatar Koin Profil 3D (`ProfileAvatarCoin` & `coinMetal`)
- Di kartu profil, user dapat mengganti jenis logam koin avatar (`COIN_METALS` / `nextCoinMetal` `func[21615]` / `getCoinMetalTint` `func[32285]`: misalnya `silver`, `bimetal`, `toned` dengan palet `COIN_METAL_HSL`).
- Dirender menggunakan Skia shader & animasi kemiringan (`ProfileAvatarCoinRelief`, `ProfileAvatarCoinShine`, `ProfileAvatarCoinPortraitShade`, `ProfileAvatarCoinLegend`).
- Pilihan `coinMetal` disimpan lokal di `AsyncStorage` sekaligus disinkronkan ke server melalui `supabase.auth.updateUser({ coinMetal })` (`updateProfileCoinMetal` `func[57518]`, `useProfileCoinMetalSync`).

---

## Bagian III — Panduan Replikasi untuk **Trackit**

Hal-hal terbaik dari Qalta yang sangat layak diterapkan di **Trackit**:

1. **Offscreen PNG Bridge untuk Widget Android (Chart & Ikon):**
   - Jika memakai `react-native-android-widget` atau `expo-widgets` (Glance), jangan memaksakan grafik/ikon SVG kompleks dirender oleh UI widget Android native. Gunakan pola Qalta (`renderAndroidSpendingChart` & `BudgetWidgetIconCapture`): render grafik Skia/SVG ke file **PNG versi Light & Dark** di cache lokal setiap kali data berubah, lalu kirim path file-nya ke widget.
2. **Satu Pengaturan `homeAddButtons` untuk Home & Widget Sekaligus:**
   - Biarkan user memilih aksi utama yang paling sering dipakai (**Manual**, **Scan QRIS/Struk**, atau **Suara**). Konsistensi posisi dan tombol aksi antara layar Home dan Widget membuat muscle-memory user jauh lebih cepat.
3. **Budget Widget dengan Layar Konfigurasi (`APPWIDGET_CONFIGURE`):**
   - Membuat 1 `BudgetWidgetProvider` + `ConfigurationActivity` memungkinkan user Trackit memasang beberapa widget budget sekaligus di Home Screen (mis. satu untuk *Makan*, satu lagi untuk *Transport*), masing-masing terikat ke `budgetId` yang dipilih.
4. **Mode Privasi Saldo (`HIDDEN_AMOUNT_MASK`) Sinkron ke Widget:**
   - Pastikan saat user menyembunyikan angka saldo di aplikasi Trackit, snapshot widget ikut diperbarui ke simbol masker (`••••`) agar nominal keuangan tetap aman di Home Screen HP.
5. **Custom Currency Symbol & Custom Icon (Opsional Lanjutan):**
   - Long-press pada daftar mata uang untuk kustomisasi simbol (`Rp` vs `IDR`) mudah dibuat dan sangat disukai user Indonesia. Sementara untuk editor ikon kategori, bisa dimulai dari pemilihan warna + ikon Lucide/emoji terlebih dahulu sebelum membangun cropper gambar Skia penuh.
