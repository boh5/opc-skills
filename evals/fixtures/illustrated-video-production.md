# Synthetic illustrated-video production fixture

All names, text, metrics and artifacts below are synthetic. They describe an imaginary local project, not existing audio or video files. Use them for a pre-production/diagnostic task only; do not claim to have played or generated media.

## Approved direction

The owner has accepted an original character called Dot, with a lopsided round head, two hair curls and an orange jumper; a rough ink line with flat color; and the candidate voice `Violet-2`. They request the complete supplied script, in a vertical video, keeping the already accepted opening. No fixed final duration was specified. The source/reference subtitle file came from a different language and runs 46 seconds.

`Violet-2` has a 12-second original conditioning clip and an exact transcript. The selected audition was synthesized from that clip and runs 21 seconds. The model configuration is Base BF16, but an old helper's default is CustomVoice 6-bit. The reference is a private, authorized project recording, not a redistributable asset. No subjective listening by an agent is recorded.

## Script segments

| Scene | Exact narration |
| --- | --- |
| S01 | 我买了一个按钮，说是能帮我省时间。按下去，它真的替我整理好了桌面。 |
| S02 | 可第二天，我花了一上午，研究怎样把这个按钮设置得更省时间。 |
| S03 | 后来我才发现，我最喜欢的功能，是把它关掉。 |

The current edit contains only S01 and S02. There is no recorded narration or picture for S03. The author has proposed padding those first two scenes to match the 46-second source subtitles and calling the video complete.

## Draft artwork and timing

- The opening is an approved wide room illustration with Dot and a small device on a table.
- The S02 draft uses this same full picture continuously for 20 seconds, with five tiny zoom changes; its top third carries changing summaries of the narration.
- All pictures reserve blank space at both top and bottom. One draft already displays the device switched off while S02 narration is still building toward the reveal in S03.
- The project has 24 fps. Audio was concatenated using original durations; scene frames were separately rounded up. End-of-file measurements show progressive drift.
- An excerpt caption is split into `它真的替我整理好了桌` / `面。`.

## Audio evidence

- S01 first ASR pass recognized an unrelated phrase; a second pass without a full-script prompt matches the complete expected text. Both outputs are available as records.
- S02 ASR claims a match, but the supplied human review says the real WAV omits `一上午`. A forced aligner assigns those missing characters times anyway.
- One audition is fast with perfect ASR; the owner says it sounds artificial. The chosen Violet-2 has longer pauses and is preferred by the owner.
- In a separate completed test export, FFprobe reports correct duration and streams. Relative to the mixed master, non-silent opening/middle/ending samples all lag by 64 ms. It is not the current project and its result must not be applied blindly to this project's progressively growing drift.
