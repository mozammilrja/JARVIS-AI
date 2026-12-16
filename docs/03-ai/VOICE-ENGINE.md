# Voice Engine Specification — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the fully offline voice pipeline (`apps/backend/src/jarvis/voice/`) that lets the user talk to JARVIS hands-free or via Push-to-Talk in English, Hindi, and Hinglish: PipeWire capture, `openWakeWord` wake detection, `Silero VAD` endpointing, `Faster Whisper` speech-to-text, sentence-streamed `Piper` / `Kokoro` text-to-speech, barge-in, device management, and the privacy guarantees that forbid hidden recording (`VOICE-001`–`VOICE-015`, `SEC-013`, `PERF-006`).

## 2. Scope

- **In Scope:** Audio capture/playback threading, wake-word and PTT activation, VAD segmentation, STT model selection and language handling, Hinglish strategy, TTS engine routing and voice profiles (`voice_profiles`), streaming LLM→TTS overlap, barge-in, follow-up window, voice state machine and events, model lifecycle, privacy and Emergency Stop behavior.
- **Out of Scope:** Orb/overlay visuals ([VOICE-OVERLAY.md](../08-ui-ux/VOICE-OVERLAY.md)); voice intent handling and tool scoping (`voice_agent`, [AGENT-REGISTRY.md](AGENT-REGISTRY.md)); test fixtures and benchmarks ([VOICE-TEST-PLAN.md](../12-testing/VOICE-TEST-PLAN.md)).

## 3. Dependencies

| Dependency | Reference | Purpose |
| :--- | :--- | :--- |
| **Functional Requirements** | [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) | `VOICE-001`–`VOICE-015`, `AI-013` |
| **Non-Functional Requirements** | [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) | `PERF-006`, `PERF-008`, `SEC-010`, `SEC-011`, `SEC-013`, `TEST-006` |
| **Technology Stack** | [TECHNOLOGY-STACK.md](../02-architecture/TECHNOLOGY-STACK.md) | `openWakeWord` + `Silero VAD` (`onnxruntime`), `Faster Whisper`, `Piper`, `Kokoro`, `FFmpeg`, PipeWire (`POC-04`) |
| **Concurrency** | [CONCURRENCY-MODEL.md](../02-architecture/CONCURRENCY-MODEL.md) | Dedicated realtime audio thread; bounded `ThreadPool(max=2)` for STT |
| **Hardware Tiers** | [HARDWARE-REQUIREMENTS.md](../13-deployment/HARDWARE-REQUIREMENTS.md) | STT/TTS model size per tier, RAM budgets |
| **Database / API / Events** | [DATABASE-SCHEMA.md](../06-database/DATABASE-SCHEMA.md), [REST-API-SPECIFICATION.md](../07-api/REST-API-SPECIFICATION.md), [EVENT-CATALOG.md](../07-api/EVENT-CATALOG.md) | `voice_profiles`; `/api/v1/voice/*`; `voice.*` events |
| **UI Screens** | [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md) | `SCR-019`–`SCR-024`, `SCR-087`, `SCR-089` |

## 4. Component Responsibilities

### 4.1 Modules

| Component | Runs On | Responsibility |
| :--- | :--- | :--- |
| **`AudioCapture`** | Realtime audio thread | `sounddevice` (PortAudio via `pipewire-pulse`) input stream, 16 kHz mono `int16`, 20 ms hardware blocks re-framed into a lock-free ring buffer (≈ 10 s). Opens the device **only** when PTT is held or continuous mode is opted in. |
| **`WakeWordDetector`** | Realtime audio thread | `openWakeWord` ONNX, 80 ms frames (1,280 samples); default `hey_jarvis` model; custom models from `~/.local/share/jarvis-ai/models/wakeword/` (`VOICE-002`). |
| **`VoiceActivityDetector`** | Realtime audio thread | `Silero VAD` ONNX, 512-sample (32 ms) windows; speech probability stream for endpointing and barge-in (`VOICE-009`). |
| **`AudioPreprocessor`** | Worker pool | Optional FFmpeg/`numpy` DC removal, loudness normalization to −20 dBFS RMS, resampling for non-16 kHz devices (`VOICE-010`). |
| **`WhisperSTT`** | `ThreadPool(max=2)` | `faster-whisper` (CTranslate2) partial and final transcription, language detection (`VOICE-005`, `VOICE-014`). |
| **`TTSRouter`** | Event loop | Chooses engine/voice per utterance from `voice_profiles` and `spoken_language` (§4.5). |
| **`PiperTTS` / `KokoroTTS`** | Worker pool | ONNX synthesis per sentence; Piper 22.05 kHz, Kokoro 24 kHz; resampled to device rate. |
| **`PlaybackController`** | Realtime output thread | PipeWire output stream with ≤ 40 ms buffers; immediate flush on barge-in or stop. |
| **`VoiceSessionManager`** | Event loop | State machine (§4.2), follow-up window, cancellation wiring to `TurnExecutionPipeline`, emits `voice.*` events. |

### 4.2 State Machine

Backend states match `voice.state.changed` in [EVENT-CATALOG.md](../07-api/EVENT-CATALOG.md): `idle`, `listening`, `transcribing`, `thinking`, `speaking`, `muted`. The overlay's `wake_armed` is the UI rendering of `idle` with continuous mode enabled, and `emergency_stopped` is the UI rendering of `muted` while `security.emergency_stop` lockdown is active ([VOICE-OVERLAY.md](../08-ui-ux/VOICE-OVERLAY.md) §2).

```mermaid
stateDiagram-v2
    [*] --> idle
    idle --> listening: Wake word >= threshold / PTT pressed
    listening --> transcribing: VAD end-of-speech / PTT released / 30s cap
    listening --> idle: No speech within 5s (false wake)
    transcribing --> thinking: voice.transcript.final
    thinking --> speaking: First TTS sentence ready
    speaking --> listening: Barge-in (VAD speech during playback)
    speaking --> listening: Playback done + follow-up window (VOICE-007)
    listening --> idle: Follow-up window expired (8s)
    idle --> muted: User mute / Emergency Stop
    listening --> muted: User mute / Emergency Stop
    speaking --> muted: Emergency Stop
    muted --> idle: Unmute / E-Stop reset
```

### 4.3 Activation & Endpointing Parameters

| Parameter | Default | Range / Notes | Requirement |
| :--- | :--- | :--- | :--- |
| Continuous wake listening | **Off** | Explicit opt-in in `SCR-023` | `VOICE-003`, `SEC-013` |
| Wake threshold | `0.5` | `0.3`–`0.8` slider with live test meter (DET-curve range in `VOICE-TEST-PLAN.md`) (`SCR-020`) | `VOICE-002` |
| Wake activation | 2 consecutive frames ≥ threshold | Reduces single-frame false accepts | `TEST-006` FAR/FRR |
| Wake refractory period | `2.0 s` | Ignores re-triggers during/after activation | — |
| Pre-roll kept on wake | `300 ms` | From ring buffer, so the first word is not clipped | — |
| Push-to-Talk | `Ctrl+Space` | Global shortcut (`COMPUTER-CONTROL.md` §4.4) and Orb button | `VOICE-004` |
| VAD speech threshold | `0.5` | Hysteresis: exit at `0.35` | `VOICE-009` |
| End-of-speech silence | `700 ms` | `500`–`1500 ms`; PTT mode ends on key release instead | — |
| Max utterance | `30 s` | Hard cap; longer dictation uses chat input | `SEC-009` |
| Follow-up window | `8 s` | Opens after TTS completes without new wake word | `VOICE-007` |

**Latency budget (`PERF-006`, `AC-VOICE-01`):** end of "Hey JARVIS" → `voice.wake_word.detected` < 500 ms = frame accumulation (≤ 160 ms) + inference (~10 ms/frame on CPU) + event dispatch (< 20 ms), leaving margin for scheduling jitter.

### 4.4 Speech-to-Text & Language Handling

| Hardware Tier | Default Model | Compute | Notes |
| :--- | :--- | :--- | :--- |
| Minimum | `base` (`tiny` on < 10 GB RAM) | `int8` CPU | Onboarding recommends `whisper:tiny` with `60s` idle unload |
| Recommended | `small` | `int8` CPU or `float16` CUDA | Default for EN/HI/Hinglish |
| High-end | `large-v3-turbo` / `medium` | `float16` CUDA | Best code-switching quality |

- **Partials:** every ~800 ms while `listening`, re-decode the growing buffer with `beam_size=1` → `voice.transcript.partial` (ephemeral). **Final:** after endpoint, decode with `beam_size=5`, `temperature` fallback `[0.0, 0.2, 0.4]`, `condition_on_previous_text=False` → `voice.transcript.final`.
- **Language detection (`VOICE-014`):** detect on the first 3 s, restricted to `{en, hi}` (and others enabled in `SCR-024`). Classification:
  - `en` if P(en) ≥ 0.75; `hi` if P(hi) ≥ 0.75;
  - `hinglish` otherwise, or when a Devanagari/Latin mixed-script ratio or a Hinglish lexicon hit rate (> 15% of tokens) is observed in the transcript.
- **Hinglish transcription:** decoded with `language="hi"` and an `initial_prompt` containing a short romanized Hinglish sample to bias toward code-mixed output; `SCR-024` lets the user choose transcript script (`Devanagari` or `Roman`). Roman output uses a deterministic transliteration pass. Exact accuracy for each model size is validated in `POC-04` and measured by `TEST-006` WER fixtures.
- **Low-confidence transcripts:** if average log-probability < −1.0 or `no_speech_prob` > 0.6, `voice_agent` asks the user to repeat rather than acting (`AGENT-REGISTRY.md` §4).

### 4.5 Text-to-Speech Routing (`VOICE-006`, `VOICE-012`–`VOICE-014`)

| `spoken_language` | Primary Engine / Voice | Fallback | Notes |
| :--- | :--- | :--- | :--- |
| `en` | `Kokoro` (if installed, Recommended/High tiers) | `Piper` `en_US` / `en_GB` voice | Kokoro optional higher-quality English (`TECHNOLOGY-STACK.md`) |
| `hi` | `Piper` `hi_IN` voice | Kokoro Hindi voice (if validated in `POC-04`) | Devanagari text input |
| `hinglish` | `Piper` `hi_IN` after Roman→Devanagari transliteration of Hindi tokens; English tokens kept | `Piper` `en_US` reading Roman text | Validated in Phase 0/3 (`TECHNOLOGY-STACK.md` §2 open item) |

- **Voice profiles:** `voice_profiles(engine, voice_model_id, language_code, speech_speed, is_default)`; one default per `language_code`.
- **Speed (`VOICE-013`):** API and UI accept `0.75`–`2.0` (the stricter requirement range; the DB `CHECK` permits `0.5`–`2.0`). Piper uses `length_scale = 1 / speed`; Kokoro uses its native `speed` parameter — both alter duration without pitch shift.
- **Text normalization before synthesis:** strip Markdown, collapse code blocks to "code shown in chat", expand units and numbers in the target language, drop URLs (`voice_agent` output contract).

### 4.6 Streaming LLM → TTS & Barge-In (`VOICE-008`)

- `SentenceChunker` consumes `chat.stream.delta` tokens and emits a sentence at `.`, `?`, `!`, `।` (Hindi danda), or after 25 words; synthesis of sentence *n+1* overlaps playback of sentence *n* ([HIGH-LEVEL-DESIGN.md](../02-architecture/HIGH-LEVEL-DESIGN.md)).
- **Barge-in:** while `speaking`, VAD keeps running on the mic. Speech probability ≥ `0.6` for 3 consecutive windows (≈ 96 ms) → `PlaybackController.flush()`, `voice.tts.stopped(reason="barge_in")`, cancel the in-flight turn via `CancellationToken` (`SEC-010`), transition to `listening`. Target: audio stops within **200 ms** (`AC-VOICE-02`).
- **Echo handling:** recommends the PipeWire `echo-cancel` module (WebRTC AEC) as the capture source; without AEC, barge-in sensitivity is raised (`0.75`) and speaker-output energy gating suppresses self-triggering.

### 4.7 Devices & Noise Suppression (`VOICE-010`, `VOICE-011`)

- Device list and defaults come from PipeWire (`pactl`/`wpctl` via `PipeWireAudioAdapter`, [LINUX-INTEGRATION.md](../04-desktop/LINUX-INTEGRATION.md) §4.2); hot-switching reopens streams within 300 ms without restarting the session.
- Noise suppression is applied at the PipeWire layer (user-enabled `filter-chain` noise suppressor or `echo-cancel` virtual source) selected in `SCR-022`; JARVIS does not ship a kernel/daemon-level audio module.

### 4.8 Model Lifecycle (`PERF-008`)

| Model | Load Trigger | Idle Unload | Approx. RAM |
| :--- | :--- | :--- | :--- |
| `openWakeWord` + `Silero VAD` | Continuous mode enabled / PTT first use | On continuous-mode disable | ~40–55 MB |
| `Faster Whisper` | First utterance | `300 s` (`60 s` on low-RAM) | ~350 MB – 1.5 GB |
| `Piper` / `Kokoro` | First TTS request | `300 s` | ~80 MB – 400 MB |

### 4.9 Local runtime and wire format

Install the backend `[voice]` extra and PipeWire utilities, plus FFmpeg. Audio runs through `pw-record` and `pw-play` as signed mono PCM on anonymous pipes. This uses native PipeWire policy and avoids a PortAudio dependency. Optional noise suppression uses FFmpeg's FFT denoiser. Install trusted assets below the app data directory in `models/whisper/<id>/` (CTranslate2 model, config, tokenizer and vocabulary), `models/piper/<id>.onnx` with adjacent `.onnx.json`, and optionally `models/wakeword/<id>.onnx`. Select models by basename. The default `hey_jarvis` is bundled with openWakeWord. No application code fetches missing assets. The initial voice implementation uses Piper for both English and Hindi. Install a default profile for each language, or use model names starting with `en_` and `hi_` for automatic selection. Chat receives the final transcript as a local conversation, with tool calls disabled on voice turns.

Control responses and `voice.state.changed` include `state`, `mic_active`, `continuous`, nullable `error`, nullable `session_id`, and `config` per OpenAPI. Status also includes `devices` (id, name, kind input/output) and `models` (arrays of installed whisper, wake and piper identifiers). Profiles are returned in `profiles`. The UI displays an indicator for the entire pending and active session and acknowledges it per WebSocket specification. Use `enable` for continuous opt-in and `stop` to revoke. Opt-in is audited but never reopens the mic across launches. Push-to-talk ends capture on release. A continuous device change requests a fresh acknowledgement. A lost device stops the session until the user restarts it.

## 5. Data Flow

```mermaid
flowchart LR
    Mic["PipeWire Mic\n(16 kHz mono)"] --> Ring["Ring Buffer\n(realtime thread)"]
    Ring --> Wake["openWakeWord\n(80 ms frames)"]
    PTT["PTT Ctrl+Space"] --> Sess
    Wake -- "voice.wake_word.detected" --> Sess["VoiceSessionManager"]
    Ring --> VAD["Silero VAD\n(32 ms windows)"]
    VAD --> Sess
    Sess --> STT["Faster Whisper\n(partials + final)"]
    STT -- "voice.transcript.final" --> Agent["supervisor_agent -> voice_agent"]
    Agent -- "chat.stream.delta" --> Chunk["SentenceChunker"]
    Chunk --> Router["TTSRouter"]
    Router --> TTS["Piper / Kokoro"]
    TTS --> Out["PlaybackController\n(PipeWire out)"]
    VAD -- "speech during playback" --> Barge["Barge-in: flush + cancel turn"]
    Barge --> Out
```

## 6. Error Handling

- **No input device / PipeWire restart:** `ERR_RES_NOT_FOUND`; state → `muted` with `NoAudioSink`/no-mic status in `SCR-022`; automatic retry when PipeWire signals device availability.
- **Model file missing/corrupt:** `ERR_RES_NOT_FOUND` with download/repair action in `SCR-086`; PTT still available if only wake model is missing.
- **STT overload** (both workers busy): newest utterance queued (depth 1); older pending partial decodes dropped.
- **TTS failure:** falls back to the next engine in §4.5; if all fail, the reply is shown in chat only with a notice.
- **Emergency Stop (`SEC-011`):** closes input stream, flushes output, cancels STT/TTS jobs, state → `muted`; capture stays blocked (`ERR_SEC_EMERGENCY_STOP_ACTIVE`) until reset in `SCR-081`.

## 7. Security & Performance Considerations

- **No hidden recording (`SEC-013`, `VOICE-015`).** The input stream is open only in `listening`, PTT, or opted-in continuous mode, and every open stream is reflected in the Orb (`SCR-087`) and tray (`SCR-089`) indicators; the backend refuses to open capture if the UI has not acknowledged the indicator within 1 s of session start.
- **RAM-only audio.** Buffers are discarded after transcription; optional debug clip saving is off by default ([DATA-PRIVACY.md](../09-security/DATA-PRIVACY.md) §2).
- **Fully offline.** No component makes network calls; models are loaded from the local models directory (`AC-VOICE-03`).
- **Voice cannot approve.** `High`/`Critical` actions requested by voice pause at `SCR-090`; spoken "yes" is never treated as approval (`AGENT-REGISTRY.md` §8).
- **Idle CPU (`PERF-003`).** In continuous mode, wake + VAD inference costs ≈ 1–3% of one core; VAD runs only when wake score > 0.1 or the session is active, to stay within the `< 2%` idle target where possible.

## 8. Edge Cases

- **Bluetooth headset HFP switch:** opening the mic forces low-quality profile; recommend wired mic or PTT for Bluetooth (`HARDWARE-REQUIREMENTS.md`).
- **TV/video speech triggering wake word:** consecutive-frame rule, threshold tuning, and 5 s no-speech timeout limit impact; FAR is tracked per release.
- **User speaks Hindi to an English-default profile:** detected `hi` overrides reply language unless `SCR-024` forces English.
- **Wake word spoken during `speaking`:** treated as barge-in.
- **Screen locked:** continuous listening pauses by default when the GNOME session locks (configurable).

## 9. Acceptance & Testing References

- **Acceptance Criteria:** `AC-VOICE-01` (wake < 500 ms + indicator), `AC-VOICE-02` (barge-in stops audio within 200 ms), `AC-VOICE-03` (EN/HI/Hinglish offline transcription) in [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md).
- **Testing:** `TEST-006` benchmarks (wake FAR/FRR, VAD segmentation, WER) in [VOICE-TEST-PLAN.md](../12-testing/VOICE-TEST-PLAN.md); `TC-E2E-07` (Orb opt-in privacy) in [E2E-TEST-PLAN.md](../12-testing/E2E-TEST-PLAN.md); latency in [PERFORMANCE-TEST-PLAN.md](../12-testing/PERFORMANCE-TEST-PLAN.md).

## 10. Related Documents

- [VOICE-OVERLAY.md](../08-ui-ux/VOICE-OVERLAY.md) | [AGENT-REGISTRY.md](AGENT-REGISTRY.md) | [PROMPT-MANAGEMENT.md](PROMPT-MANAGEMENT.md) | [HARDWARE-REQUIREMENTS.md](../13-deployment/HARDWARE-REQUIREMENTS.md) | [DATA-PRIVACY.md](../09-security/DATA-PRIVACY.md) | [PHASE-00-POC.md](../14-roadmap/PHASE-00-POC.md)
