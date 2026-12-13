import struct

BUNDLE = r"c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle"
STRINGS_FILE = r"c:\Rivaldi\qalta-reverse\analysis\hbc_strings_exact.txt"

with open(BUNDLE, "rb") as f:
    data = f.read()

strings = {}
with open(STRINGS_FILE, "rb") as f:
    for raw in f:
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        idx = line.find(": ")
        if idx > 0 and line[:idx].isdigit():
            strings[int(line[:idx])] = line[idx + 2:]

FUNC_COUNT = 62447
funcs = []
for fid in range(FUNC_COUNT):
    base = 128 + fid * 12
    w0, w1, w2 = struct.unpack_from("<III", data, base)
    if (w2 >> 29) & 1:
        o = struct.unpack_from("<9I", data, w0 & 0x1FFFFFF)
        funcs.append((fid, o[0], o[3], o[4]))
    else:
        funcs.append((fid, w0 & 0x1FFFFFF, w1 & 0x7FFF, (w1 >> 15) & 0x1FFFF))

targets = {
    44362: "VoiceLanguagesScreen",
    47864: "VoiceLanguagesField",
    51627: "useSpeechRecognition",
    51628: "useSpeechRecognitionEvent",
    56201: "ExpoSpeechRecognitionModule",
    32600: "alertSpeechRecognitionError",
    115210: "useAudioRecorder",
    87894: "qalta://?voice=start",
    68537: "/settings/voice-languages",
    117825: "getSpeechRecognitionServices",
}

print("=== FUNCTIONS REFERENCING VOICE TARGET SIDS ===")
found_fids = set()
for sid, label in targets.items():
    pat = struct.pack("<I", sid) if sid >= 65536 else struct.pack("<H", sid)
    hits = []
    for fid, off, sz, fsid in funcs:
        if sz < 16000 and pat in data[off:off+sz]:
            hits.append((fid, strings.get(fsid, "?"), sz))
            found_fids.add(fid)
    print(f"  [{sid}] {label}: {hits}")

# Also search all function names containing Voice, Speech, Audio, Mic, Recording, Language
print("\n=== FUNCTION NAMES MATCHING voice / speech / audio / mic / lang ===")
for fid, off, sz, fsid in funcs:
    fn = strings.get(fsid, "")
    fl = fn.lower()
    if any(k in fl for k in ["voice", "speech", "audiorecord", "mic", "transcrib"]) and sz > 20:
        print(f"  func[{fid}] '{fn}' sz={sz}")
        found_fids.add(fid)
