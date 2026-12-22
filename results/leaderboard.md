#### Speech-to-text: Sinhala

| Service | Audio | WER % (95% CI) | CER % (95% CI) | WER % across repeats | Final transcript p50 (ms) | Clips | Failed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| elevenlabs-scribe-v3 | 16k | 16.8 (11.2-22.6) | 7.5 (3.8-12.0) | 16.3-16.8 (3 runs) | - | 60 | 0 |
| elevenlabs-scribe-v2 | 16k | 17.3 (12.8-22.0) | 3.9 (2.5-5.2) | 17.1-18.1 (3 runs) | - | 60 | 0 |
| azure-stt | 16k | 17.8 (12.1-24.4) | 5.9 (3.0-9.5) | 17.8-17.8 (3 runs) | 937 | 60 | 0 |
| aws-transcribe | 16k | 19.9 (14.5-26.2) | 4.7 (3.2-6.2) | 19.9-20.2 (3 runs) | 859 | 60 | 0 |
| google-chirp2 | 16k | 23.4 (16.4-30.1) | 8.7 (5.2-12.6) | 23.1-23.4 (3 runs) | - | 60 | 0 |
| elevenlabs-scribe-v3 | 8k-phone | 16.0 (10.9-21.7) | 6.8 (3.8-10.3) | 14.2-20.2 (3 runs) | - | 60 | 0 |
| azure-stt | 8k-phone | 18.9 (12.7-25.9) | 6.2 (3.3-9.9) | 18.9-19.9 (3 runs) | 999 | 60 | 0 |
| aws-transcribe | 8k-phone | 19.9 (14.7-25.8) | 4.8 (3.3-6.4) | 19.9-20.7 (3 runs) | 837 | 60 | 0 |
| elevenlabs-scribe-v2 | 8k-phone | 25.7 (19.5-32.8) | 10.2 (5.4-16.1) | 24.9-25.7 (3 runs) | - | 60 | 0 |
| google-chirp2 | 8k-phone | 29.9 (22.3-37.7) | 10.9 (7.3-14.9) | 29.4-30.2 (3 runs) | - | 60 | 0 |

#### Speech-to-text: Sri Lankan English

| Service | Audio | WER % (95% CI) | CER % (95% CI) | WER % across repeats | Final transcript p50 (ms) | Clips | Failed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| elevenlabs-scribe-v2 | 16k | 11.2 (6.9-16.2) | 5.7 (3.5-8.3) | 11.2-11.5 (3 runs) | - | 60 | 0 |
| elevenlabs-scribe-v3 | 16k | 17.6 (11.6-23.6) | 12.1 (7.4-17.3) | 16.7-18.0 (3 runs) | - | 60 | 0 |
| google-chirp2 | 16k | 19.1 (14.2-24.5) | 12.9 (9.0-17.7) | 19.1-19.1 (3 runs) | - | 60 | 0 |
| aws-transcribe | 16k | 20.2 (15.0-25.8) | 14.0 (9.7-19.0) | 20.0-20.2 (3 runs) | 941 | 60 | 0 |
| azure-stt | 16k | 23.4 (17.6-29.8) | 15.5 (10.9-20.9) | 23.1-23.4 (3 runs) | 968 | 60 | 0 |
| elevenlabs-scribe-v2 | 8k-phone | 9.6 (6.4-13.6) | 4.5 (2.9-6.5) | 9.6-10.4 (3 runs) | - | 60 | 0 |
| elevenlabs-scribe-v3 | 8k-phone | 18.2 (12.0-24.3) | 12.4 (7.6-17.5) | 18.0-18.5 (3 runs) | - | 60 | 0 |
| aws-transcribe | 8k-phone | 20.2 (15.2-25.6) | 13.8 (9.7-18.6) | 19.9-20.2 (3 runs) | 940 | 60 | 0 |
| google-chirp2 | 8k-phone | 20.2 (15.1-25.7) | 14.3 (10.0-19.3) | 20.2-20.5 (3 runs) | - | 60 | 0 |
| azure-stt | 8k-phone | 23.7 (18.1-29.6) | 16.2 (11.5-21.5) | 22.9-23.7 (3 runs) | 1028 | 60 | 0 |

#### Speech-to-text: Code-mixed

| Service | Audio | WER % (95% CI) | CER % (95% CI) | Mixed error % | Sinhala words % | English words % | WER % across repeats | Final transcript p50 (ms) | Clips | Failed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| elevenlabs-scribe-v2 | 16k | 38.8 (32.5-45.5) | 33.2 (26.8-39.6) | 22.6 | 24.0 | 17.9 | 37.6-39.3 (3 runs) | - | 60 | 0 |
| elevenlabs-scribe-v3 | 16k | 43.4 (38.6-48.6) | 44.1 (39.0-49.8) | 19.6 | 14.0 | 26.5 | 42.0-44.1 (3 runs) | - | 60 | 0 |
| google-chirp2 | 16k | 49.0 (43.8-54.3) | 46.8 (42.5-51.1) | 24.5 | 16.6 | 31.5 | 49.0-49.0 (3 runs) | - | 60 | 0 |
| aws-transcribe | 16k | 50.8 (46.2-55.3) | 49.1 (45.2-53.1) | 25.4 | 19.2 | 32.1 | 50.8-50.8 (3 runs) | 883 | 60 | 0 |
| azure-stt | 16k | 60.7 (56.8-64.7) | 51.3 (47.4-55.5) | 36.7 | 35.1 | 35.8 | 60.7-60.7 (3 runs) | 942 | 60 | 0 |
| elevenlabs-scribe-v2 | 8k-phone | 33.3 (26.8-40.2) | 26.9 (20.9-33.3) | 21.5 | 22.5 | 17.9 | 30.9-33.3 (3 runs) | - | 60 | 0 |
| elevenlabs-scribe-v3 | 8k-phone | 45.3 (40.4-50.4) | 46.1 (41.3-51.0) | 20.6 | 15.5 | 25.9 | 42.7-45.3 (3 runs) | - | 60 | 0 |
| aws-transcribe | 8k-phone | 50.6 (46.0-55.0) | 48.8 (45.0-52.9) | 25.2 | 18.8 | 32.1 | 50.3-50.6 (3 runs) | 870 | 60 | 0 |
| google-chirp2 | 8k-phone | 51.3 (45.8-56.8) | 47.9 (43.4-52.3) | 29.8 | 18.5 | 39.5 | 50.1-51.3 (3 runs) | - | 60 | 0 |
| azure-stt | 8k-phone | 61.4 (57.0-65.7) | 51.5 (47.5-55.6) | 38.8 | 36.5 | 39.5 | 61.4-62.4 (3 runs) | 1038 | 60 | 0 |

#### Text-to-speech intelligibility (round trip)

| Voice | Lane | Round-trip CER % (95% CI) | First audio p50 ms | Judge STT | Clips |
| --- | --- | --- | --- | --- | --- |
| azure-thilini | Sri Lankan English | 12.5 (5.1-22.2) | 132 | azure-stt | 20 |
| azure-sameera | Code-mixed | 52.4 (45.1-60.1) | 183 | azure-stt | 21 |
| azure-thilini | Code-mixed | 54.4 (46.5-62.5) | 182 | azure-stt | 21 |
| azure-thilini | Sinhala | 10.2 (5.7-16.1) | 178 | azure-stt | 23 |
| azure-sameera | Sinhala | 10.7 (6.3-16.8) | 192 | azure-stt | 23 |

_Lower is better everywhere. See docs/methodology.md for how each number is computed._
_A dash for final transcript time means a batch service: it answers after the whole clip is uploaded, so there is no live-streaming delay to measure._
