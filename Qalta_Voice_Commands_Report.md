# Laporan Analisis & Blueprint: Fitur Input Suara (Voice Commands) — Qalta APK

Dokumen ini menjelaskan secara menyeluruh arsitektur dan implementasi fitur **Voice Commands / Input Suara** pada **Qalta (`com.tokkozhin.qaltaapp` v2.3.1, build 35)** berdasarkan analisis statis terhadap [AndroidManifest_decoded.xml](file:///c:/Rivaldi/qalta-reverse/analysis/AndroidManifest_decoded.xml), [app.config](file:///c:/Rivaldi/qalta-reverse/Qalta_extracted/assets/app.config), dan [index.android.bundle](file:///c:/Rivaldi/qalta-reverse/Qalta_extracted/assets/index.android.bundle) (Hermes Bytecode v99).

Dokumen ini juga menyertakan blueprint agar fitur serupa dapat direplikasi dan dioptimalkan pada aplikasi **Trackit**.

---

## 1. Gambaran Besar Arsitektur (Dual-Engine Voice Pipeline)

Berbeda dengan fitur Scan Struk yang selalu mengirim gambar ke AI, Qalta merancang **dua jalur pengenalan suara** yang saling melengkapi agar hemat kuota/biaya sekaligus punya cadangan saat speech-to-text bawaan OS bermasalah:

1. **Jalur Utama — On-Device / OS Speech Recognition (`expo-speech-recognition`):**
   - Mengubah suara menjadi teks langsung lewat engine ucapan sistem Android/iOS, sambil menggerakkan animasi gelombang suara (`volumechange`).
   - Hasil teks final (`speechTranscript`) baru dikirim ke Supabase Edge Function **`openai`** (`mode: 'voice'`) untuk diparsing menjadi transaksi JSON.
2. **Jalur Kedua / Fallback — Cloud Audio Recording (`expo-audio` + WAV Silence Trimmer):**
   - Aktif otomatis jika:
     - Bahasa yang dipilih adalah bahasa yang tidak didukung penuh OS (`CLOUD_SPEECH_LOCALE = 'kk-KZ'`, dicek di `isCloudSpeechLanguage` `func[33492]`), **atau**
     - Engine ucapan OS mengalami error jaringan (`fallbackFromOsNetwork`, `func[60143]`).
   - Merekam audio (`audio/wav` atau fallback `audio/m4a`) maksimal 30 detik, mendeteksi suara via metering mikrofon, memangkas bagian hening di awal/akhir file WAV (`trimPcmWav`), lalu mengirim `{ audio: { base64, mediaType }, languages }` ke Edge Function **`openai`**, yang mengembalikan `transcript` + `transactions`.

```mermaid
flowchart TD
    A["User tekan SpeechButton<br/>atau buka qalta://?voice=start"] --> B["Cek bahasa (speechLanguage)<br/>& isCloudSpeechLanguage ('kk-KZ')"]
    B -- "OS Speech didukung" --> C["ExpoSpeechRecognitionModule.requestPermissionsAsync<br/>& cek getSupportedLocales"]
    C --> D["Mulai Speech Recognition<br/>Events: start, result, volumechange, error, end"]
    D -- "Error 'network'" --> E["fallbackFromOsNetwork<br/>Pindah ke Cloud Audio"]
    D -- "Final transcript OK" --> F["useHomeStore.generate(speechTranscript, 'voice')"]

    B -- "Cloud Speech Locale" --> E
    E --> G["startCloudVoiceRecording (expo-audio)<br/>MAX_VOICE_RECORDING_MS = 30.000 ms"]
    G --> H["prepareSupportedRecorder<br/>Coba WAV (LINEARPCM) -> fallback M4A (AAC)"]
    H --> I["stopCloudVoiceRecording -> processStoppedRecording"]
    I --> J["findSpeechWindowFromMetering<br/>(Threshold -40 dBFS, Debounce 120 ms)"]
    J -- "Tidak ada suara" --> Z["Abort: no_speech_window"]
    J -- "Ada suara" --> K["trimPcmWav (jika audio/wav)<br/>Pad awal 150 ms, Pad akhir 250 ms"]
    K --> L["arrayBufferToBase64 -> useHomeStore.generate({ audio, languages }, 'voice')"]

    F --> M["POST /functions/v1/openai (Bearer JWT, mode: 'voice')"]
    L --> M
    M --> N["applyCategoryHistoryToScannedTransactions +<br/>resolveGeneratedTransactionCurrencies"]
    N --> O["GeneratedTransactions Sheet (Preview, Retry, Simpan SQLite)"]
```

---

## 2. Konfigurasi Android, Izin, & Deep Link

### 2.1 Permission & `<queries>` di `AndroidManifest.xml`
Pada [AndroidManifest_decoded.xml](file:///c:/Rivaldi/qalta-reverse/analysis/AndroidManifest_decoded.xml) dan [app.config](file:///c:/Rivaldi/qalta-reverse/Qalta_extracted/assets/app.config):
- **Permissions:**
  - `android.permission.RECORD_AUDIO`
  - `android.permission.MODIFY_AUDIO_SETTINGS`
- **`<queries>` untuk layanan pengenalan suara (`android.speech.RecognitionService`):**
  - `com.google.android.googlequicksearchbox` (Google App)
  - `com.google.android.tts` (Speech Recognition & Synthesis from Google)
  - `com.google.android.as` (Android System Intelligence — penting untuk on-device speech recognition di Android modern)
- **Plugin Expo:**
  - `expo-speech-recognition` (dengan `androidSpeechServicePackages` berisi 3 package di atas)
  - `expo-audio` (`enableBackgroundPlayback: false`, `enableBackgroundRecording: false`)

### 2.2 Pemicu Autostart (`qalta://?voice=start`)
- Widget Android (`HomeSummaryWidget` — tombol ikon `qalta_menu_microphone`) dan bagian Automation (`AutomationScreen` `func[33970]`) membuka deep link **`qalta://?voice=start`**.
- Hook **`useVoiceDeepLinkAutostart`** (`func[33577]`) memantau `useIsForeground()` dan parameter rute `voice`: ketika aplikasi berada di foreground dengan `voice === 'start'`, sesi suara otomatis dimulai.

---

## 3. Pengaturan Bahasa Suara (`/settings/voice-languages`)

- **Route & Screen:** `/settings/voice-languages` (`./(app)/settings/voice-languages.tsx`, `VoiceLanguagesScreen` `func[36427]`, dipanggil dari `VoiceLanguagesField` `func[35371]` di `SettingsScreen`, serta di onboarding lewat `StepVoiceLanguage` `func[33850]`).
- **Daftar Pilihan Bahasa (`useSpeechLanguageOptions` `func[33858]` & `getSmartSpeechLanguageOptions` `func[33865]`):**
  - Memanggil `ExpoSpeechRecognitionModule.getSupportedLocales()` (`locales` & `installedLocales`, `func[60157]`).
  - Memprioritaskan bahasa aplikasi saat ini (`getLocale()`), `CLOUD_SPEECH_LOCALE` (`kk-KZ`), serta daftar locale yang sudah diunduh/didukung perangkat, lalu ditampilkan dengan bendera (`getLocaleFlagEmoji`) dan nama bahasa lokal (`getLocaleDisplayName`).
- **Penyimpanan Pilihan (`speechLanguage`):**
  - Disimpan di store (`partialize` `func[11187]`) sebagai `speechLanguage` dan dikirim saat memulai pengenalan suara maupun sebagai hint bahasa (`buildTranscriptionLanguages`) saat rekaman dikirim ke server.

---

## 4. Detail Teknis Jalur 1: `expo-speech-recognition`

Diatur oleh `useSpeechRecognition` (`func[33490]`), `func[48942]`, `func[57323..57327]`, dan `func[60143..60146]`:

1. **Pengecekan Izin & Locale (`func[60146]`):**
   - Memanggil `ExpoSpeechRecognitionModule.requestPermissionsAsync()`.
   - Mengecek `granted`, mengecek ketersediaan `getSupportedLocales()`, dan menormalkan kode locale lewat `getCanonicalLocaleCode`.
   - Di Android, juga memeriksa package penyedia layanan ucapan (termasuk `com.google.android.as`).
2. **Event Listeners (`func[48942]`):**
   - **`start`:** Menandai status aktif & memicu haptic ringan (`triggerImpactHaptic('light')`).
   - **`volumechange`:** Memperbarui `voiceVolumeShared` (`useSharedValue`) untuk menggerakkan animasi **`VoiceShade`** (`func[33489]` — radial gradient SVG reaktif) dan **`VoiceRecordingAnimation` / `VoiceWave`** (`func[33638]` / `func[33943]`).
   - **`result` (`func[57325]`):** Membaca `results[0].transcript` dan memeriksa `isFinal`. Menyimpan teks ke `speechTranscript` di `useHomeStore`.
   - **`error` (`func[57326]`):**
     - Menangani kode error: `no-speech`, `speech-timeout`, `network`, `not-allowed`, `service-not-allowed`, `language-not-supported`, `busy`, `interrupted`, `audio-capture`.
     - Jika error adalah `'network'` pada perangkat dengan koneksi/layanan speech bermasalah, memicu **`fallbackFromOsNetwork`** ke jalur Cloud Voice Recording (`startCloudVoiceRecording`).
     - Error lainnya ditampilkan lewat **`alertSpeechRecognitionError`** (`func[33576]`).
   - **`end` (`func[57324]`):**
     - Jika sudah menerima hasil final (`receivedFinalResult`) dan `speechTranscript` valid, langsung memanggil `useHomeStore.generate(speechTranscript, 'voice')`.
     - Jika kosong tanpa error sebelumnya, menampilkan alert `'no-speech'`.
   - Mendukung **Retry** via **`retryVoicePrompt`** (`func[49005]`), yang memeriksa `speechTranscript.length >= MIN_GENERATION_PROMPT_LENGTH` lalu memanggil ulang `useHomeStore.generate`.

---

## 5. Detail Teknis Jalur 2: Cloud Voice Recording (`expo-audio`) & PCM WAV Trimming

Konstanta inti pipeline ini didefinisikan di `func[5044]`:

| Konstanta | Nilai di Bytecode | Fungsi |
|---|---|---|
| `CLOUD_SPEECH_LOCALE` | `'kk-KZ'` | Bahasa yang otomatis memakai Cloud Voice Recording |
| `MAX_VOICE_RECORDING_MS` | `30000` (30 detik) | Batas durasi maksimum sekali rekam |
| `SPEECH_METERING_THRESHOLD` | `-40` (dBFS) | Ambang batas volume agar dianggap sebagai ucapan |
| `SPEECH_ONSET_DEBOUNCE_MS` | `120` ms | Durasi minimum suara di atas `-40 dBFS` agar bukan noise sesaat |
| `SPEECH_TRIM_LEADING_PAD_MS` | `150` ms | Bantalan waktu sebelum awal ucapan saat memotong WAV |
| `SPEECH_TRIM_TRAILING_PAD_MS` | `250` ms | Bantalan waktu setelah akhir ucapan saat memotong WAV |

### Alur Eksekusi (`func[57331..57340]`):
1. **Persiapan Audio (`startCloudVoiceRecording` `func[57334]`):**
   - Meminta izin rekaman `requestRecordingPermissionsAsync()` (`expo-audio`).
   - Mengatur mode audio lewat `setAudioModeAsync`.
   - Memanggil `prepareSupportedRecorder` (`func[57332]`): mencoba **`VOICE_RECORDING_OPTIONS_WAV`** (`IOSOutputFormat.LINEARPCM`, `AudioQuality.LOW` → `audio/wav`), dan jika recorder gagal disiapkan pada perangkat tertentu, fallback ke **`VOICE_RECORDING_OPTIONS_M4A`** (`IOSOutputFormat.MPEG4AAC`, `AudioQuality.LOW` → `audio/m4a`).
   - Mulai merekam (`recorder.record()`) dengan timer batas `MAX_VOICE_RECORDING_MS` (30 detik).
2. **Berhenti & Pemotongan Hening (`stopCloudVoiceRecording` `func[57338]` & `processStoppedRecording` `func[57337]`):**
   - Mengumpulkan sampel metering mikrofon (`samples: [{ at / timeMs, metering }]`).
   - Menjalankan **`findSpeechWindowFromMetering`** (`func[33564]`): mencari rentang `[startMs, endMs]` di mana volume melewati `-40 dBFS` minimal selama `120 ms`, ditambah padding awal `150 ms` dan akhir `250 ms`.
   - Jika tidak ditemukan jendela suara yang valid, proses berhenti dengan status `no_speech_window` sehingga **tidak membuang kuota request ke server AI**.
   - Jika formatnya `audio/wav`, memanggil **`trimPcmWav`** (`func[57337]`) untuk memangkas byte PCM di luar `[startMs, endMs]` (mempercepat upload & menghemat biaya transkripsi AI!).
   - Mengonversi buffer audio final menjadi string base64 lewat `arrayBufferToBase64`, lalu mengembalikan `{ base64, mediaType, trimmedDurationMs, originalDurationMs }`.
3. **Pengiriman ke Edge Function (`func[62227]` & `func[55044]`):**
   - Memanggil `useHomeStore.generate(..., 'voice')` dengan:
     - `audio: { base64, mediaType }`
     - `languages: buildTranscriptionLanguages(speechLanguage, getLocale())`
     - Beserta konteks standar (`selectedAccount`, `accounts`, `categories`, `now`, `dateFormat`, `weekday`).
   - Di server (`POST /functions/v1/openai`), backend melakukan transkripsi audio + ekstraksi transaksi, lalu mengembalikan `result`/`transactions`, `transcript`, dan `counts.total_voice_requests`.

---

## 6. Panduan Replikasi untuk **Trackit**

Untuk menghadirkan fitur Input Suara sekelas Qalta di **Trackit** (khususnya untuk pengguna berbahasa Indonesia):

1. **Gunakan Hybrid Strategy yang Sama (OS Speech First, Cloud Audio Fallback):**
   - Di Android, `expo-speech-recognition` dengan package `com.google.android.googlequicksearchbox` / `com.google.android.as` sangat akurat untuk bahasa **Indonesia (`id-ID`)**, gratis, dan instan!
   - Gunakan `expo-speech-recognition` sebagai jalur utama sehingga Trackit **hanya mengirim teks singkat** (mis. `"Beli kopi kenangan 25 ribu pakai QRIS BCA"`) ke LLM teks (sangat murah/muat di Free Tier), bukan file audio.
   - Siapkan `expo-audio` hanya sebagai fallback jika speech service OS error `'network'` atau tidak tersedia di HP user (mis. HP Huawei tanpa GMS).
2. **Jangan Lupa Voice Activity / Metering Check:**
   - Pola `findSpeechWindowFromMetering` (`-40 dBFS`, debounce `120 ms`) mencegah request kosong ke AI jika user tidak sengaja menekan tombol mic.
3. **Panduan & Contoh Kalimat (`VoiceGuideSheet`):**
   - Qalta menyediakan `VoiceGuideSheet` berisi contoh ucapan sesuai kondisi akun user (`resolveVoiceGuideExampleProps` `func[33486]` mengecek apakah user punya >= 2 akun untuk contoh transfer, atau fitur hutang aktif untuk contoh hutang). Trackit bisa menampilkan contoh lokal Indonesia seperti:
     - Pengeluaran: *"Makan siang warteg 22 ribu cash"*
     - Pemasukan: *"Terima gaji 8 juta masuk ke BCA"*
     - Transfer: *"Pindahin 500 ribu dari Mandiri ke GoPay"*
4. **Sematkan di Home Widget & Long-Press / Shortcut:**
   - Tambahkan deep link `trackit://?voice=start` + hook `useVoiceDeepLinkAutostart` agar widget Home Screen bisa langsung membuka input suara dalam 1 ketukan.
