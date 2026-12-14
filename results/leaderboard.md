#### Speech-to-text: Sinhala

| Service | Audio | WER % (95% CI) | CER % (95% CI) | Final transcript p50 (ms) | Clips | Failed |
| --- | --- | --- | --- | --- | --- | --- |
| elevenlabs-scribe-v2 | 16k | 0.0 (0.0-0.0) | 0.0 (0.0-0.0) | - | 1 | 0 |
| elevenlabs-scribe-v3 | 16k | 0.0 (0.0-0.0) | 0.0 (0.0-0.0) | - | 1 | 0 |
| aws-transcribe | 16k | 20.0 (20.0-20.0) | 9.4 (9.4-9.4) | 939 | 1 | 0 |
| azure-stt | 16k | 40.0 (40.0-40.0) | 3.1 (3.1-3.1) | 1001 | 1 | 0 |

#### Speech-to-text: Sri Lankan English

| Service | Audio | WER % (95% CI) | CER % (95% CI) | Final transcript p50 (ms) | Clips | Failed |
| --- | --- | --- | --- | --- | --- | --- |
| elevenlabs-scribe-v3 | 16k | 0.0 (0.0-0.0) | 0.0 (0.0-0.0) | - | 1 | 0 |
| aws-transcribe | 16k | 9.1 (9.1-9.1) | 6.9 (6.9-6.9) | 973 | 1 | 0 |
| azure-stt | 16k | 9.1 (9.1-9.1) | 5.2 (5.2-5.2) | 680 | 1 | 0 |
| elevenlabs-scribe-v2 | 16k | 9.1 (9.1-9.1) | 5.2 (5.2-5.2) | - | 1 | 0 |

#### Speech-to-text: Code-mixed

| Service | Audio | WER % (95% CI) | CER % (95% CI) | Mixed error % | Sinhala words % | English words % | Final transcript p50 (ms) | Clips | Failed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| elevenlabs-scribe-v2 | 16k | 21.4 (0.0-42.9) | 20.3 (0.0-43.8) | 14.3 | 11.1 | 20.0 | - | 2 | 0 |
| aws-transcribe | 16k | 35.7 (28.6-42.9) | 46.4 (37.5-54.1) | 7.1 | 0.0 | 20.0 | 1310 | 2 | 0 |
| elevenlabs-scribe-v3 | 16k | 35.7 (28.6-42.9) | 46.4 (37.5-54.1) | 0.0 | 0.0 | 0.0 | - | 2 | 0 |
| azure-stt | 16k | 57.1 (42.9-71.4) | 52.2 (43.8-59.5) | 28.6 | 33.3 | 20.0 | 954 | 2 | 0 |

#### Text-to-speech intelligibility (round trip)

| Voice | Lane | Round-trip CER % (95% CI) | First audio p50 ms | Judge STT | Clips |
| --- | --- | --- | --- | --- | --- |
| azure-thilini | Sri Lankan English | 3.4 (3.4-3.4) | 90 | azure-stt | 1 |
| azure-sameera | Code-mixed | 56.5 (53.1-59.5) | 278 | azure-stt | 2 |
| azure-thilini | Code-mixed | 58.0 (46.9-67.6) | 168 | azure-stt | 2 |
| azure-thilini | Sinhala | 3.1 (3.1-3.1) | 201 | azure-stt | 1 |
| azure-sameera | Sinhala | 18.8 (18.8-18.8) | 437 | azure-stt | 1 |

_Lower is better everywhere. See docs/methodology.md for how each number is computed._
