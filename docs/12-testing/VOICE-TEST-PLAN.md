# Voice Test Plan — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Verify the fully local voice pipeline — `openWakeWord` wake word, `Silero VAD`, `Faster Whisper` STT, `Piper`/`Kokoro` TTS, barge-in, PipeWire device handling, and privacy indicators — for accuracy, latency, robustness, and privacy across **English, Hindi, and Hinglish** (`TEST-006`, `VOICE-001`–`VOICE-015`, `PERF-006`).

> [!IMPORTANT]
> Only two voice numbers are product requirements: wake-word latency `< 500 ms` (`PERF-006`, `AC-VOICE-01`) and barge-in stop `< 200 ms` (`AC-VOICE-02`). All WER/CER, FAR/FRR, and TTS thresholds below are **provisional targets** to be baselined in Phase 0 (`POC-04`) and ratified in Phase 3. They are not verified measurements.

## 2. Scope

- **In Scope:**
  - Offline WAV-fixture tests in CI (no microphone, no PipeWire daemon) for VAD segmentation, STT accuracy, wake-word scoring, TTS synthesis, and state-machine timing.
  - Hardware-loop tests on reference machines using a PipeWire virtual source (`pw-loopback` / null sink) to inject audio with sample-accurate timestamps.
  - Manual acoustic sessions (real speakers, real rooms) for FAR soak tests and Bluetooth/USB device behavior.
- **Out of Scope:**
  - Cloud STT/TTS (not part of the default pipeline).
  - Speaker identification / voice biometrics (not a requirement).
  - Languages beyond EN/HI/Hinglish (extensible later via Whisper multilingual models).

## 3. Dependencies

- [VOICE-ENGINE.md](../03-ai/VOICE-ENGINE.md) | [VOICE-OVERLAY.md](../08-ui-ux/VOICE-OVERLAY.md) (`SCR-087`)
- [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) (`VOICE-001`–`VOICE-015`) | [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md) (`AC-VOICE-01`–`AC-VOICE-03`)
- [HARDWARE-REQUIREMENTS.md](../13-deployment/HARDWARE-REQUIREMENTS.md) (STT model per tier, Bluetooth HFP edge case)
- [TECHNOLOGY-STACK.md](../02-architecture/TECHNOLOGY-STACK.md) (`POC-04`) | [PHASE-00-POC.md](../14-roadmap/PHASE-00-POC.md)
- [CONCURRENCY-MODEL.md](../02-architecture/CONCURRENCY-MODEL.md) (STT/TTS off the event loop)
- [TESTING-STRATEGY.md](TESTING-STRATEGY.md) (`TEST-006`)

## 4. Audio Fixture Corpus

| Corpus ID | Content | Target Size | Format | Source & Consent |
| :--- | :--- | :---: | :--- | :--- |
| `VX-EN` | English commands & dictation (Indian-accented and other accents) | 2 h, ≥ 20 speakers | 16 kHz mono PCM WAV + reference transcript | Public: LibriSpeech `test-clean`/`test-other` (CC BY 4.0) + project-recorded commands |
| `VX-HI` | Hindi commands & dictation | 1.5 h, ≥ 15 speakers | 16 kHz WAV + Devanagari transcript | Public: Mozilla Common Voice `hi` (CC0), Google FLEURS `hi_in` (CC BY 4.0) |
| `VX-HG` | Hinglish (code-switched) commands — e.g., "JARVIS, mera Docker build kyun fail ho raha hai?" | 1.5 h, ≥ 15 speakers | 16 kHz WAV + dual transcripts (Romanized and Devanagari) | **Must be project-recorded with written consent** — no adequate public Hinglish command set is assumed |
| `VX-WAKE+` | "Hey JARVIS" positives in quiet, TV, fan, keyboard, café noise at SNR 20/10/5 dB, near/far field | ≥ 1,000 utterances | 16 kHz WAV | Project-recorded with consent + noise augmentation |
| `VX-WAKE-` | Negative audio: podcasts, TV, Hindi/English conversation, music, meetings, phonetically similar phrases ("hey Travis", "jars") | ≥ 24 h | 16 kHz WAV | Public-domain/CC audio + recorded sessions |
| `VX-BARGE` | Assistant TTS playback with overlapping user speech at known offsets | 200 clips | Stereo (playback/mic) WAV | Generated |

Fixture manifests record license, speaker consent ID, and SHA-256 per file. No user recordings from real JARVIS usage are ever added to fixtures.

## 5. Metrics, Methods & Thresholds

### 5.1 Speech Recognition (WER / CER)

| Language | Primary Metric | Model (Tier 2 default) | Provisional Target | Normalization Rules |
| :--- | :--- | :--- | :---: | :--- |
| English | WER | `faster-whisper small` `int8` | `<= 12%` on `VX-EN` commands; report LibriSpeech separately | Lowercase, strip punctuation, expand numerals via `whisper_normalizer` English rules |
| Hindi | WER **and** CER | `faster-whisper small` (`language="hi"`) | WER `<= 30%`, CER `<= 15%` | Unicode NFC, Devanagari only; nukta and chandrabindu variants folded; punctuation stripped |
| Hinglish | Mixed-script WER (MS-WER) | `faster-whisper small` (auto / `language="hi"` A/B) | `<= 35%` | Both hypothesis and reference transliterated to a single Roman scheme before scoring; report raw WER too |
| All | Command intent accuracy (transcript → correct tool via `DS-TOOL`) | — | `>= 90%` EN, `>= 80%` HI/Hinglish | End-to-end with [AI-EVALUATION-PLAN.md](AI-EVALUATION-PLAN.md) |

> [!NOTE]
> Whisper may emit Hindi speech in Devanagari, Urdu script, or Romanized text depending on decoding settings. Hinglish WER is meaningless without the transliteration normalization above; the chosen decoding strategy (forced `hi`, auto-detect, or initial-prompt biasing) must be selected empirically in Phase 3 and recorded in [VOICE-ENGINE.md](../03-ai/VOICE-ENGINE.md).

Tier 1 (`tiny`/`base` `int8`) results are reported separately; targets above apply to Tier 2. Tier 3 (`medium`/`large-v3-turbo`) is reported as an upper bound.

### 5.2 Wake Word (FAR / FRR / Latency)

| Metric | Definition | Provisional Target | Requirement |
| :--- | :--- | :---: | :--- |
| False Accept Rate (FAR) | False triggers per hour on `VX-WAKE-` | `<= 0.5 / hour` at default sensitivity | `VOICE-001`, `VOICE-002` |
| False Reject Rate (FRR) | Missed "Hey JARVIS" in `VX-WAKE+` at SNR ≥ 10 dB | `<= 5%` (quiet), `<= 10%` (10 dB) | `VOICE-001` |
| Detection latency | End of trigger phrase (labeled offset) → `voice.state=listening` WS event | p95 `< 500 ms` | `PERF-006`, `AC-VOICE-01` |
| Indicator latency | `voice.state=listening` → mic LED visible on `SCR-087` and tray (`SCR-089`) | p95 `< 100 ms` | `VOICE-015`, `SEC-013` |
| DET curve | FAR vs FRR across sensitivity thresholds `0.3`–`0.8` | Published per release | `VOICE-002` |

FAR is computed on continuous playback (not segmented clips) so that the VAD/wake interaction and refractory period are exercised realistically.

### 5.3 VAD, Barge-In, TTS & Devices

| Metric | Method | Provisional Target | Requirement |
| :--- | :--- | :---: | :--- |
| VAD segmentation F1 | Frame-level speech/non-speech vs. labels on `VX-EN`/`VX-HI` with noise | `>= 0.90` | `VOICE-009` |
| End-of-speech delay | True end of speech → VAD end event | p95 `<= 700 ms` (configurable silence window) | `VOICE-005`, `VOICE-009` |
| Barge-in stop time | User speech onset → TTS audio output halted | p95 `< 200 ms` | `VOICE-008`, `AC-VOICE-02` |
| Barge-in false trigger | Assistant's own TTS (echo) triggering barge-in | `<= 2%` of playbacks with speakers | `VOICE-008`, `VOICE-010` |
| TTS real-time factor | Synthesis time / audio duration (Piper, Kokoro) | `<= 0.3` (Piper, Tier 1 CPU) | `VOICE-006` |
| Time to first audio | Final LLM sentence → first TTS sample played | p95 `<= 400 ms` (Piper) | `VOICE-006`, `VOICE-007` |
| Speed control | `0.75x`–`2.0x` playback; pitch deviation | Pitch shift `< 1 semitone` | `VOICE-013` |
| Device hot-switch | Change PipeWire input/output mid-session | Recovery `< 1 s`, no crash, no orphan stream | `VOICE-011` |
| Offline guarantee | Full pipeline with network namespace denying egress | Zero outbound connections | `VOICE-014`, `AC-VOICE-03` |

## 6. Test Case Matrix (`TC-VOICE-01` – `TC-VOICE-16`)

| Test Case ID | Mode | Scenario | Pass Criteria | Mapped IDs |
| :--- | :--- | :--- | :--- | :--- |
| `TC-VOICE-01` | Fixture (CI) | Wake-word scoring on a 5-min positive/negative subset | No regression vs. stored baseline (± 1 pt FRR); model loads via ONNX runtime | `VOICE-001`, `TEST-006` |
| `TC-VOICE-02` | Hardware loop (nightly) | Full `VX-WAKE-` 24 h soak via PipeWire virtual source | FAR target met; DET curve archived | `VOICE-001`, `VOICE-002` |
| `TC-VOICE-03` | Hardware loop | 200 labeled positives injected with timestamps | Detection latency p95 `< 500 ms`; FRR target met | `PERF-006`, `AC-VOICE-01` |
| `TC-VOICE-04` | Fixture (CI) | Custom wake-word model + sensitivity change via settings | New model/threshold applied without restart; invalid model rejected | `VOICE-002` |
| `TC-VOICE-05` | Integration (CI) | Continuous mode default state; toggle opt-in/out | Default **OFF**; no audio stream opened while off; opt-in persisted and audited | `VOICE-003`, `SEC-013` |
| `TC-VOICE-06` | Integration + E2E | Push-to-Talk via UI button and global shortcut (Wayland portal or fallback, X11) | Capture starts/stops on press/release; works when continuous mode is off | `VOICE-004`, `DESKTOP-013` |
| `TC-VOICE-07` | Fixture (CI) | STT accuracy on `VX-EN`, `VX-HI`, `VX-HG` 10-min CI subsets | WER/CER within 1 pt of stored baseline | `VOICE-005`, `VOICE-014`, `TEST-006` |
| `TC-VOICE-08` | Workstation (Phase 3/10) | STT accuracy on full corpora per hardware tier | Section 5.1 targets met on Tier 2; Tier 1/3 reported | `VOICE-005`, `VOICE-014` |
| `TC-VOICE-09` | Fixture (CI) | VAD segmentation with noise augmentation | F1 and end-of-speech targets met | `VOICE-009`, `VOICE-010` |
| `TC-VOICE-10` | Hardware loop | Barge-in using `VX-BARGE` over speakers and headphones | Stop time p95 `< 200 ms`; echo false-trigger target met | `VOICE-008`, `AC-VOICE-02` |
| `TC-VOICE-11` | Fixture (CI) | TTS synthesis for EN (`en_US`/`en_IN` voices) and HI (`hi_IN`) incl. Hinglish text routing | Correct voice selected per language/script; RTF target met; no crash on mixed script | `VOICE-006`, `VOICE-012`, `VOICE-014` |
| `TC-VOICE-12` | Fixture (CI) | Playback speed `0.75x`, `1.0x`, `1.5x`, `2.0x` | Duration ratio within ± 3%; pitch target met | `VOICE-013` |
| `TC-VOICE-13` | Hardware loop | Follow-up window after response | Follow-up captured without wake word within configured window; window closes on timeout | `VOICE-007` |
| `TC-VOICE-14` | Manual + hardware | Hot-switch USB mic ↔ built-in mic ↔ Bluetooth headset (HFP/A2DP) | Recovery `< 1 s`; user notified of profile switch; no stuck "listening" state | `VOICE-011`, `VOICE-010` |
| `TC-VOICE-15` | E2E + integration | Mic indicator on `SCR-087`, `SCR-089`, top HUD for every capture state; E-Stop during capture | Indicator visible whenever stream open (zero frames captured while hidden); E-Stop closes stream `< 100 ms` | `VOICE-015`, `UI-002`, `SEC-011`, `SEC-013` |
| `TC-VOICE-16` | Integration | Pipeline in network-denied namespace with all models cached | Full voice turn completes; zero egress attempts; missing model yields clear setup error, not cloud fallback | `VOICE-014`, `AC-VOICE-03`, `AI-015` |

## 7. Tooling & Execution Commands

```bash
# CI fixture suite (no microphone / PipeWire needed)
pytest apps/backend/tests/voice -m "not hardware" -v

# STT accuracy report on full corpora (workstation)
pytest apps/backend/tests/voice/test_stt_accuracy.py -m "hardware" --stt-model=small --report=voice-wer.json

# Hardware-loop latency & FAR soak through a PipeWire virtual source
pw-loopback --capture-props='media.class=Audio/Sink node.name=jarvis-test-sink' &
pytest apps/backend/tests/voice/test_wake_latency.py -m "hardware" --source=jarvis-test-sink
```

### 7.1 Reproducing the offline synthetic smoke run

Use the checkout virtual environment. Model setup is a separate networked action that verifies the fixed SHA-256 checksums in `scripts/voice-models.json` and refuses to overwrite existing files. Review the upstream voice/model licenses before distribution.

```bash
.venv/bin/python -m pip install -e 'apps/backend[dev,voice]'
.venv/bin/python scripts/setup-voice.py --poc
.venv/bin/python spikes/poc04_voice.py
```

The first run on Ubuntu 26.04.1 and Python 3.14 is recorded in `.jarvis/poc/poc04.json`. It contains one positive synthetic wake phrase and three negatives, timing offsets against a 2% peak-amplitude proxy, Silero thresholds, Piper synthesis and raw Whisper WER/CER by model size. The small model had the best Hindi and mixed-script results in this sample, with 60% Hindi raw WER and 33.33% raw mixed-script WER. The Hindi result misses the provisional 30% target. Broader consented corpora and reference hardware remain necessary before any release claims. This run doesn't exercise physical devices, live event delivery, speaker echo cancellation, ambient soak or normalized mixed-script WER.

For use in the application, `.venv/bin/python scripts/setup-voice.py` installs only the small Whisper model and English/Hindi Piper voices into the XDG data directory. Both provisioning modes are opt-in. Neither enables audio capture.

## 8. Exit Criteria

- **Phase 0 (`POC-04`):** `openWakeWord` ("hey_jarvis" model, ONNX inference) + `Silero VAD` + `faster-whisper` run on Python 3.12 on Ubuntu 24.04 Tier 1 hardware; first latency and WER baseline recorded; `VX-HG` recording plan approved.
- **Phase 3 gate:** `TC-VOICE-01`, `03`–`07`, `09`–`13`, `15`, `16` pass; provisional thresholds ratified or revised in this document (`TEST-006`).
- **Phase 10 release gate:** All `TC-VOICE-*` pass on Tier 1 and Tier 2 reference machines; `TC-VOICE-02` 24 h soak meets FAR target; results published per tier.

## 9. Related Documents

- [TESTING-STRATEGY.md](TESTING-STRATEGY.md) | [PERFORMANCE-TEST-PLAN.md](PERFORMANCE-TEST-PLAN.md) | [AI-EVALUATION-PLAN.md](AI-EVALUATION-PLAN.md) | [E2E-TEST-PLAN.md](E2E-TEST-PLAN.md)
- [VOICE-ENGINE.md](../03-ai/VOICE-ENGINE.md) | [VOICE-OVERLAY.md](../08-ui-ux/VOICE-OVERLAY.md) | [HARDWARE-REQUIREMENTS.md](../13-deployment/HARDWARE-REQUIREMENTS.md)
- [REQUIREMENTS-TRACEABILITY.md](../16-validation/REQUIREMENTS-TRACEABILITY.md)
