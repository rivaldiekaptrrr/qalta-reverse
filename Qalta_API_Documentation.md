# Dokumentasi API & Endpoint Backend — Qalta (`com.tokkozhin.qaltaapp`)

Dokumen ini merupakan inventarisasi seluruh endpoint backend, Supabase Edge Functions, Postgres RPC, tabel PostgREST, endpoint Web/MCP, serta API pihak ketiga yang ditemukan dari hasil analisis statis **Qalta APK v2.3.1 (build 35 / Expo SDK 58)** pada [index.android.bundle](file:///c:/Rivaldi/qalta-reverse/Qalta_extracted/assets/index.android.bundle) (Hermes Bytecode v99) dan [app.config](file:///c:/Rivaldi/qalta-reverse/Qalta_extracted/assets/app.config).

> [!IMPORTANT]
> Dokumen ini dibuat dari sisi **klien (APK)** karena source code server hilang. Seluruh URL, slug Edge Function, nama RPC, nama tabel, dan key publik yang tercatat di bawah ini **teramati langsung** di dalam APK. Kode server-side (isi Edge Function, fungsi SQL/RLS Postgres, server `qalta.app`, dan secret API key seperti `OPENAI_API_KEY`) tidak tersimpan di dalam APK.

---

## 1. Peta Arsitektur Backend

```mermaid
flowchart LR
    App["Qalta Mobile App<br/>(com.tokkozhin.qaltaapp v2.3.1)"]

    subgraph Supabase["Supabase (vxlheojdtnvspecwxkbx.supabase.co)"]
        Auth["Auth (/auth/v1)<br/>Google / Apple / Email"]
        EdgeOpenAI["Edge Function<br/>/functions/v1/openai"]
        EdgeCloud["Edge Function<br/>/functions/v1/space_cloud"]
        EdgeDel["Edge Function<br/>/functions/v1/delete_account"]
        RPC["Postgres RPC<br/>sync_server_now<br/>mcp_is_premium"]
        REST["PostgREST (/rest/v1)<br/>currency_rate_snapshots, spaces,<br/>space_members, categories, budget_categories"]
    end

    subgraph WebMCP["Qalta Web & MCP (qalta.app)"]
        MCPEndpoint["https://qalta.app/mcp"]
        Consent["https://qalta.app/oauth/consent/"]
        Legal["/privacy-policy & /terms-and-conditions"]
    end

    subgraph External["API Pihak Ketiga"]
        FX["Currency Mirrors<br/>floatrates.com & open.er-api.com"]
        Drive["Google Drive API v3<br/>(drive.appdata backup)"]
        Expo["Expo Push API<br/>exp.host/--/api/v2/"]
        RC["RevenueCat<br/>api.revenuecat.com"]
        Obs["Observability<br/>PostHog & Sentry"]
    end

    App --> Auth
    App --> EdgeOpenAI
    App --> EdgeCloud
    App --> EdgeDel
    App --> RPC
    App --> REST
    App --> WebMCP
    App --> FX
    App --> Drive
    App --> Expo
    App --> RC
    App --> Obs
```

---

## 2. Konfigurasi Inti & Identitas Aplikasi

Diambil dari modul konstanta aplikasi (`func[2507]` di [index.android.bundle](file:///c:/Rivaldi/qalta-reverse/Qalta_extracted/assets/index.android.bundle)) dan [app.config](file:///c:/Rivaldi/qalta-reverse/Qalta_extracted/assets/app.config):

| Konstanta | Nilai |
|---|---|
| `ANDROID_PACKAGE_NAME` | `com.tokkozhin.qaltaapp` |
| `ITUNES_ITEM_ID` | `6756010294` |
| `SUPABASE_URL` | `https://vxlheojdtnvspecwxkbx.supabase.co` |
| `SUPABASE_PUBLISHABLE_KEY` | `sb_publishable_FyDFcqezHSINMbOC1KGhVw_0hFD3VVc` |
| `QALTA_SITE_URL` | `https://qalta.app` |
| `MCP_CONSENT_URL` | `https://qalta.app/oauth/consent/` |
| `PRIVACY_POLICY_URL` | `https://qalta.app/privacy-policy` |
| `TERMS_OF_USE_URL` | `https://qalta.app/terms-and-conditions` |
| `SUPPORT_MAIL` | `help.qalta.app@outlook.com` |
| `GOOGLE_WEB_CLIENT_ID` | `890119268834-n5p2i4dnrkvosnbvtlaln080clipkibi.apps.googleusercontent.com` |
| `GOOGLE_IOS_CLIENT_ID` | `890119268834-82hh3loo28t0c2ioq3e5l5p38aminif6.apps.googleusercontent.com` |
| `REVENUE_CAT_API_KEY` | `goog_fzDaSqTNISBxAmirtLJWeNEJtAz` |
| `POSTHOG_HOST` | `https://us.posthog.com` |
| `POSTHOG_API_KEY` | `phc_tGkjOTmKOk73ia7GdkVdbDrOTC3dHFSfg207cup7jmw` |
| `SENTRY_DSN` | `https://ae7c059ea65c80548b26df2b28cafa69@o4510580190281728.ingest.de.sentry.io/4510584525160528` |
| EAS `projectId` | `579cd625-5863-4a57-a14c-88324850cde4` |

---

## 3. Supabase Core (`https://vxlheojdtnvspecwxkbx.supabase.co`)

Klien menggunakan `@supabase/supabase-js` v`2.117.2` (`func[3829]` & `func[3830]`) dengan dua instance:
- `supabase`: client terautentikasi (session user).
- `supabasePublic`: client anon/publik (dipakai misalnya untuk snapshot kurs mata uang).

Path internal standar Supabase SDK yang terdapat di bundle:
- `auth/v1` (Supabase GoTrue Auth)
- `rest/v1` (PostgREST & RPC)
- `functions/v1` (Supabase Edge Functions)

### 3.1 Supabase Auth (`/auth/v1`)
Operasi autentikasi yang dipanggil dari aplikasi:
- `supabase.auth.signInWithIdToken(...)` (`func[57136]`) — Google Sign-In & Apple Sign-In
- `supabase.auth.signInWithPassword(...)` (`func[57137]`) — Email & password login
- `supabase.auth.getUser()` (`func[57498]`) — Verifikasi session aktif
- `supabase.auth.updateUser(...)` (`func[57517]`, `func[57518]`, `func[58157]`) — Update nama tampilan (`givenName`/`familyName`), metadata profil (`coinMetal`)
- `supabase.auth.signOut()` (`func[57602]`, `func[57604]`)
- `supabase.auth.stopAutoRefresh()` (`func[57777]`)

---

### 3.2 Supabase Edge Functions (`/functions/v1/<slug>`)

Hasil pemindaian seluruh fungsi `supabase.functions.invoke(...)` di bundle menunjukkan **3 Edge Function**:

#### A. `POST /functions/v1/openai`
- **Fungsi pemanggil di klien:** `func[61590]` (dipicu dari `useHomeStore.generate` / `generateTransactions`).
- **Tujuan:** Backend AI gateway (OpenAI) untuk memproses Scan Struk (Kamera/Galeri), Share gambar/QRIS/PDF/CSV/teks dari aplikasi lain, serta Voice Input.
- **Header Wajib:**
  - `Authorization: Bearer <session.access_token>` (diambil dari `requireAuthSession`).
  - Mendukung pembatalan timeout via `AbortSignal` (`withGenerationDeadline`).
- **Konteks Request (`body`) yang dikirim klien:**
  - `mode`: `'image' | 'image_split' | 'document' | 'shared_text' | 'voice'`
  - Media / input sesuai mode:
    - `image`: `{ base64, mediaType: 'image/jpeg', width, height }`
    - `audio`: `{ base64, mediaType }`, `languages`
    - teks/dokumen prompt (`document` / `shared_text`)
  - Konteks lokal user: `selectedAccount`, daftar `accounts` & `debtAccounts`, daftar kategori `EXPENSE` & `INCOME`, waktu sekarang (`now.toISOString()`), format tanggal (`DateService.getDateFormat()`), nama hari (`getWeekdayName()`), serta enum `TransactionInterval`.
- **Response Sukses yang dibaca klien:**
  - `result` / `transactions` — daftar transaksi/transfer hasil ekstraksi
  - `counts` — pembaruan kuota (`total_image_requests`, `total_document_requests`, `total_voice_requests`)
  - `transcript` — transkrip suara (khusus mode `voice`)
- **Kode Error yang ditangani klien:**
  - `DAILY_LIMIT_REACHED`, `TOTAL_LIMIT_REACHED`
  - `PROMPT_TOO_LONG`
  - `TRANSCRIPTION_TIMEOUT`, HTTP `408`, HTTP `504`
  - HTTP `401` / `Unauthorized`

*(Detail pipeline pra-pemrosesan gambar dan share intent juga terdokumentasi di [Qalta_Scan_Share_Blueprint.md](file:///c:/Rivaldi/qalta-reverse/Qalta_Scan_Share_Blueprint.md).)*

#### B. `POST /functions/v1/space_cloud`
- **Slug & Wrapper di klien:** `func[4329]` (`'space_cloud'`) dan `func[56739]` (`?anon_0_invokeSpaceCloud`).
- **Tujuan:** Endpoint terpusat untuk manajemen **Cloud Spaces**, kolaborasi multi-user, dan sinkronisasi data (`push`/`pull`).
- **Guard & Error di wrapper:**
  - Memeriksa `authUserId`, mengembalikan error seperti `FIRST_PARTY_SESSION_REQUIRED`, `UNAUTHORIZED`, `AUTH_REQUIRED`, `PREMIUM_REQUIRED`, `CLOUD_SPACE_LIMIT`, `SPACE_CLOUD_ERROR`.
- **Operasi / Pemanggil yang teramati:**

| Fungsi Klien | Action / Pola Payload yang Teramati | Keterangan |
|---|---|---|
| `promoteSpaceRemote` (`func[30972]`) | `action: 'promote'`, `id`, `name` | Mengubah local space menjadi cloud space |
| `createSpaceInviteRemote` (`func[30973]`) | `action: 'create_invite'`, `spaceId` | Membuat token undangan join space |
| `acceptSpaceInviteRemote` (`func[30974]`) | `action: 'accept_invite'`, `token` | Bergabung ke space lewat token undangan (`error_invalid_invite`, `error_invite_expired`, `error_invite_used`) |
| `leaveSpaceRemote` (`func[30975]`) | `action: 'leave'`, `spaceId` | Keluar dari shared space |
| `removeSpaceMemberRemote` (`func[30978]`) | `action: 'remove_member'`, `spaceId`, `userId` | Mengeluarkan anggota dari shared space |
| `listSpaceMembersRemote` (`func[30977]`, `func[56741]`) | terkait string `'list_members'`, membaca `members` | Mengambil daftar anggota space |
| `deleteSpaceRemote` (`func[30976]`) | Memanggil `invokeSpaceCloud` (`stopSharingSpace` / `deleteSharedSpace`) | Menghapus / menghentikan sharing cloud space |
| `pushBatchOnce` (`func[56730]`, `func[56731]`) | `{ ops: [{ table, action, items }], spaceId }` (`insert`, `tombstone`) | Mendorong antrean mutasi lokal (`sync_outbox`) ke server |
| `pullSpace` (`func[56735]`) | terkait string `'pull'`, memakai `pull_cursor` & `custom_icons_pull_cursor` | Menarik delta perubahan per cursor dari server |

- **Daftar 11 tabel dalam urutan sync (`func[2525]`):**
  `spaces`, `custom_icons`, `account_groups`, `accounts`, `categories`, `transfers`, `repeating_transactions`, `transactions`, `budgets`, `budget_categories`, `goals`.

#### C. `POST /functions/v1/delete_account`
- **Fungsi pemanggil di klien:** `func[57602]`.
- **Tujuan:** Menghapus akun pengguna secara permanen di backend.
- **Perilaku klien:** Memanggil `supabase.functions.invoke('delete_account', ...)`, menangani error jika user masih menjadi pemilik shared spaces (`isOwnsSharedSpacesError` / `settings.profile.owns_shared_spaces`), lalu menjalankan `clearDatabase()`, `removeCloudSpacesFromDevice()`, `clearBillingAccess()`, `supabase.auth.signOut()`, dan navigasi ke `/signin`.

---

### 3.3 Supabase Postgres RPC (`/rest/v1/rpc/<nama>`)

Hasil pemindaian seluruh panggilan `supabase.rpc(...)` di bundle menunjukkan **2 RPC**:

| Nama RPC | Fungsi Klien | Parameter / Sinyal | Kegunaan |
|---|---|---|---|
| `sync_server_now` | `func[60001]` | `abortSignal` | Mengambil timestamp/waktu server untuk sinkronisasi |
| `mcp_is_premium` | `func[60006]` | `abortSignal` | Mengecek status langganan/premium untuk fitur MCP |

---

### 3.4 Supabase PostgREST Tables (`/rest/v1/<tabel>`)

Tabel yang diquery langsung dari aplikasi melalui `supabase.from(...)` atau `supabasePublic.from(...)`:

| Tabel | Client | Operasi & Kolom yang Teramati | Fungsi Klien |
|---|---|---|---|
| `currency_rate_snapshots` | `supabasePublic` | `.select('rates, fetched_at').eq('id', 'latest').single()` | `func[54432]` |
| `spaces` | `supabase` | `.select('id').in(...).is('deleted_at', ...)`<br/>`.select('id, name, deleted_at, created_at, updated_at')`<br/>`.update({ updated_at }).eq('id', rowId)` | `func[56740]`, `func[56742]`, `func[62203]` |
| `space_members` | `supabase` | `.select('space_id').eq('user_id', ...)`<br/>`.select('space_id, role').eq('user_id', ...)` | `func[51865]`, `func[56740]`, `func[56742]` |
| `categories` | `supabase` | `.select('id,parent_id,type')` filter `space_id`, `deleted_at`, `id` | `func[62384]` |
| `budget_categories` | `supabase` | `.update(...)` filter `.eq('budget_id', rowId).eq('category_id', rowId2)` | `func[59989]` |
| *(dinamis per `table`)* | `supabase` | Helper generik: `.select('*').in('id', ...)`, `.update(...).eq('id', rowId)`, `.upsert(...).select('id')`, `.upsert(...)` | `func[59990]`, `func[59991]`, `func[59994]`, `func[59997]` |

---

## 4. Web & MCP Endpoints (`qalta.app`)

Domain `https://qalta.app` melayani halaman informasi, consent OAuth untuk MCP, serta server MCP untuk AI agent (seperti ChatGPT / klien MCP yang kompatibel):

- **`https://qalta.app`** — Situs utama (`QALTA_SITE_URL`, `func[2507]`).
- **`https://qalta.app/mcp`** — Endpoint/halaman koneksi MCP (*"Ask ChatGPT or compatible AI agents about your spending and budgets. Requires Qalta Pro and a cloud space."*, dibuka via `openUrl` di `func[49039]`).
- **`https://qalta.app/oauth/consent/`** — Halaman persetujuan OAuth untuk menghubungkan klien MCP (`MCP_CONSENT_URL`, dibuka via `openUrl` di `func[35233]`).
- **`https://qalta.app/privacy-policy`** — Kebijakan privasi (`PRIVACY_POLICY_URL`).
- **`https://qalta.app/terms-and-conditions`** — Syarat dan ketentuan (`TERMS_OF_USE_URL`).

---

## 5. Endpoint Eksternal & Layanan Pihak Ketiga

### 5.1 Kurs Mata Uang (Fallback Mirrors)
Jika pengambilan dari `supabasePublic.from('currency_rate_snapshots')` gagal atau tidak tersedia, aplikasi fallback secara berurutan ke:
1. **Mirror 1:** `GET https://www.floatrates.com/daily/usd.json` (`func[54433] loadCurrencyRatesMirror1`)
2. **Mirror 2:** `GET https://open.er-api.com/v6/latest/USD` (`func[54434] loadCurrencyRatesMirror2`)

### 5.2 Google Drive Backup (`react-native-cloud-storage`)
Digunakan untuk backup/restore database SQLite lokal pada Android (`func[4822]`, `func[4831]`, `func[4836]`):
- **REST API Base:** `https://www.googleapis.com/drive/v3`
- **Upload API Base:** `https://www.googleapis.com/upload/drive/v3`
- **OAuth Scope:** `https://www.googleapis.com/auth/drive.appdata`
- **File internal di AppData:**
  - KV metadata store: `.rncs-kv.json`
  - Pola nama file backup database: `^qalta-backup-\d{4}-\d{2}-\d{2}-\d+-[a-z0-9]+\.db$`

### 5.3 Expo Push Notifications
Terbawa melalui modul `expo-notifications` (`func[5626]`, `func[5633]`):
- **Base URL:** `https://exp.host/--/api/v2/`
- **Registrasi Token Perangkat:** `https://exp.host/--/api/v2/push/updateDeviceToken`

### 5.4 RevenueCat (Pembelian Dalam Aplikasi / Subscription)
Terintegrasi melalui `react-native-purchases` (`func[2507]` dan string SDK RevenueCat):
- **API Base:** `https://api.revenuecat.com` (termasuk path SDK `/v1/subscribers`, `/v1/receipts`)
- **Events & Static Assets:** `https://e.revenue.cat`, `https://sdk.revenuecat-static.com`
- **Public SDK Key (Android):** `goog_fzDaSqTNISBxAmirtLJWeNEJtAz`
- **ID Produk/Entitlement yang ditemukan di string table:** `qalta_plus`, `qalta_plus_monthly`, `qalta_plus_annual`, `qalta_plus_lifetime`.

### 5.5 Analytics & Crash Reporting
- **PostHog:**
  - Host: `https://us.posthog.com` (plus endpoint SDK default `https://us.i.posthog.com`, `https://eu.i.posthog.com`, `https://us-assets.i.posthog.com`, `https://eu-assets.i.posthog.com`)
  - Public Project API Key: `phc_tGkjOTmKOk73ia7GdkVdbDrOTC3dHFSfg207cup7jmw`
- **Sentry:**
  - DSN: `https://ae7c059ea65c80548b26df2b28cafa69@o4510580190281728.ingest.de.sentry.io/4510584525160528`
  - Organization / Project (di [app.config](file:///c:/Rivaldi/qalta-reverse/Qalta_extracted/assets/app.config)): `senior-pomidor` / `qalta`
  - *Catatan:* String DSN lain yang juga muncul di bundle SDK browser Sentry (`https://o447951.ingest.sentry.io/api/4509632503087104/envelope/...`) berasal dari paket internal library.

---

## 6. Yang Perlu Dibangun Ulang Jika Membuat Backend Baru

Jika ingin membangun ulang backend Qalta dari nol berdasarkan dokumentasi ini:
1. **Supabase Project baru** dengan:
   - **Auth providers:** Email/Password, Google OAuth, Apple Sign-In.
   - **Postgres Schema & RLS:**
     - 11 tabel utama yang disinkronkan (`spaces`, `custom_icons`, `account_groups`, `accounts`, `categories`, `transfers`, `repeating_transactions`, `transactions`, `budgets`, `budget_categories`, `goals`), plus `space_members` dan `currency_rate_snapshots`.
     - RPC `sync_server_now()` dan `mcp_is_premium()`.
   - **3 Edge Functions:**
     - `openai`: menerima payload multimodal/teks + konteks akun/kategori dan mengembalikan JSON transaksi + counter kuota.
     - `space_cloud`: router aksi `promote`, `create_invite`, `accept_invite`, `leave`, `remove_member`, `list_members`, delete space, `push`, dan `pull`.
     - `delete_account`: validasi kepemilikan shared space dan penghapusan user via Admin/Service Role API.
2. **Web & MCP Server (`qalta.app`):** halaman landing/legal, OAuth consent UI (`/oauth/consent/`), dan MCP server (`/mcp`) yang memverifikasi token OAuth serta status premium (`mcp_is_premium`).
