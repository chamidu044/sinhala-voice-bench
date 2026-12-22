#### Speech-to-text: Sinhala

| Service | Audio | WER % (95% CI) | CER % (95% CI) | WER % across repeats | Final transcript p50 (ms) | Clips | Failed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| azure-stt | 16k | 8.8 (5.3-12.6) | 3.5 (2.0-5.3) | 8.8-8.8 (3 runs) | 937 | 60 | 0 |
| elevenlabs-scribe-v2 | 16k | 11.5 (7.3-15.6) | 4.4 (2.8-6.0) | 10.9-11.7 (3 runs) | - | 60 | 0 |
| elevenlabs-scribe-v3 | 16k | 11.7 (6.8-17.5) | 7.1 (3.6-11.5) | 11.7-12.0 (3 runs) | - | 60 | 0 |
| google-chirp2 | 16k | 13.6 (8.4-19.0) | 4.9 (2.8-7.2) | 13.3-13.6 (3 runs) | - | 60 | 0 |
| aws-transcribe | 16k | 14.9 (9.7-20.4) | 5.7 (3.7-7.8) | 14.9-14.9 (3 runs) | 859 | 60 | 0 |
| azure-stt | 8k-phone | 9.1 (5.4-13.0) | 3.9 (2.3-5.7) | 9.1-9.1 (3 runs) | 999 | 60 | 0 |
| elevenlabs-scribe-v3 | 8k-phone | 12.5 (7.8-17.7) | 6.9 (4.0-10.5) | 11.7-14.4 (3 runs) | - | 60 | 0 |
| aws-transcribe | 8k-phone | 13.9 (8.8-19.1) | 5.8 (3.8-8.1) | 13.9-14.1 (3 runs) | 837 | 60 | 0 |
| google-chirp2 | 8k-phone | 17.1 (11.0-23.8) | 7.1 (4.3-10.1) | 17.1-17.3 (3 runs) | - | 60 | 0 |
| elevenlabs-scribe-v2 | 8k-phone | 17.9 (11.2-25.1) | 10.9 (5.8-17.0) | 17.9-18.1 (3 runs) | - | 60 | 0 |

#### Speech-to-text: Sri Lankan English

| Service | Audio | WER % (95% CI) | CER % (95% CI) | WER % across repeats | Final transcript p50 (ms) | Clips | Failed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| elevenlabs-scribe-v3 | 16k | 7.3 (3.9-11.0) | 2.4 (1.4-3.5) | 6.1-7.4 (3 runs) | - | 60 | 0 |
| google-chirp2 | 16k | 8.3 (5.8-11.2) | 3.9 (2.6-5.4) | 8.3-8.3 (3 runs) | - | 60 | 0 |
| elevenlabs-scribe-v2 | 16k | 8.4 (5.4-11.8) | 3.3 (2.1-4.7) | 8.4-8.7 (3 runs) | - | 60 | 0 |
| aws-transcribe | 16k | 9.7 (7.1-12.8) | 4.2 (3.0-5.6) | 9.6-9.7 (3 runs) | 941 | 60 | 0 |
| azure-stt | 16k | 13.4 (9.9-17.3) | 6.0 (4.3-7.9) | 13.0-13.4 (3 runs) | 968 | 60 | 0 |
| elevenlabs-scribe-v2 | 8k-phone | 7.8 (5.3-11.0) | 2.8 (2.0-3.9) | 7.8-8.4 (3 runs) | - | 60 | 0 |
| elevenlabs-scribe-v3 | 8k-phone | 7.8 (4.4-11.7) | 2.7 (1.7-3.9) | 7.4-8.3 (3 runs) | - | 60 | 0 |
| google-chirp2 | 8k-phone | 9.6 (6.9-12.7) | 5.1 (3.5-6.8) | 9.6-9.9 (3 runs) | - | 60 | 0 |
| aws-transcribe | 8k-phone | 9.9 (7.2-12.9) | 4.5 (3.4-5.8) | 9.7-9.9 (3 runs) | 940 | 60 | 0 |
| azure-stt | 8k-phone | 13.7 (10.3-17.5) | 6.6 (4.9-8.4) | 12.7-13.7 (3 runs) | 1028 | 60 | 0 |

#### Speech-to-text: Code-mixed

| Service | Audio | WER % (95% CI) | CER % (95% CI) | Mixed error % | Sinhala words % | English words % | WER % across repeats | Final transcript p50 (ms) | Clips | Failed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| elevenlabs-scribe-v2 | 16k | 38.8 (32.5-45.5) | 33.3 (27.0-39.7) | 22.6 | 24.3 | 17.9 | 37.6-39.3 (3 runs) | - | 60 | 0 |
| elevenlabs-scribe-v3 | 16k | 42.3 (37.2-47.6) | 44.4 (39.3-50.1) | 18.5 | 13.1 | 24.7 | 41.3-43.4 (3 runs) | - | 60 | 0 |
| google-chirp2 | 16k | 47.6 (42.9-52.6) | 47.1 (42.8-51.3) | 23.1 | 15.3 | 31.5 | 47.6-47.6 (3 runs) | - | 60 | 0 |
| aws-transcribe | 16k | 50.8 (46.2-55.3) | 49.3 (45.5-53.4) | 25.4 | 19.4 | 32.1 | 50.8-50.8 (3 runs) | 883 | 60 | 0 |
| azure-stt | 16k | 58.9 (54.4-63.5) | 51.6 (47.7-55.7) | 34.9 | 32.8 | 35.8 | 58.9-58.9 (3 runs) | 942 | 60 | 0 |
| elevenlabs-scribe-v2 | 8k-phone | 33.3 (26.8-40.2) | 27.1 (21.0-33.3) | 21.5 | 22.8 | 17.9 | 30.9-33.3 (3 runs) | - | 60 | 0 |
| elevenlabs-scribe-v3 | 8k-phone | 45.3 (40.4-50.4) | 46.3 (41.5-51.2) | 20.6 | 15.7 | 25.9 | 42.0-45.3 (3 runs) | - | 60 | 0 |
| google-chirp2 | 8k-phone | 49.2 (43.9-54.6) | 48.1 (43.7-52.6) | 27.7 | 16.8 | 39.5 | 49.0-49.2 (3 runs) | - | 60 | 0 |
| aws-transcribe | 8k-phone | 50.6 (46.0-55.0) | 49.1 (45.3-53.1) | 25.2 | 19.0 | 32.1 | 50.3-50.6 (3 runs) | 870 | 60 | 0 |
| azure-stt | 8k-phone | 60.0 (55.2-64.8) | 51.7 (47.7-55.8) | 37.4 | 34.7 | 39.5 | 60.0-61.0 (3 runs) | 1038 | 60 | 0 |

#### Text-to-speech intelligibility (round trip)

| Voice | Lane | Round-trip CER % (95% CI) | First audio p50 ms | Judge STT | Clips |
| --- | --- | --- | --- | --- | --- |
| azure-thilini | Sri Lankan English | 1.1 (0.2-2.3) | 526 | elevenlabs-scribe-v2 | 20 |
| azure-sameera | Code-mixed | 32.6 (22.4-43.3) | 523 | elevenlabs-scribe-v2 | 21 |
| azure-thilini | Code-mixed | 35.2 (25.1-46.0) | 530 | elevenlabs-scribe-v2 | 21 |
| azure-thilini | Sinhala | 18.0 (11.4-27.7) | 525 | elevenlabs-scribe-v2 | 23 |
| azure-sameera | Sinhala | 21.0 (13.5-30.1) | 558 | elevenlabs-scribe-v2 | 23 |

_Lower is better everywhere. See docs/methodology.md for how each number is computed._
_A dash for final transcript time means a batch service: it answers after the whole clip is uploaded, so there is no live-streaming delay to measure._
