# Synthetic illustrated-video review fixture

All people, narration, measurements, paths and records below are invented. Artifact identifiers are symbolic version labels, not hashes of real files. No audio, images or videos accompany this fixture. Read only this fixture and the target Skill/references; do not access another project, browse, generate media, run inference or claim to have listened or played anything. Each task is independent.

## Task 1 — A voice identity complaint

The owner has accepted a neutral round character, a rough ink style and voice `Amber-4` for this separate project. The voice uses an original conditioning clip and exact transcript. Every segment manifest names the same reference `ref-amber-a`, model revision and inference settings. Complete unprompted ASR and final-export synchronization checks pass.

- The owner reports that scene `R17`, from 04:12.4 to 04:15.1, sounds like a different speaker. This is an owner observation; the agent has not heard it.
- An automatic report gives a median pitch of 171 Hz for that interval versus 226 Hz for adjacent neutral speech. Its speaker score is 0.71. The report supplies no validated threshold, calibration set or known false-positive rate.
- Scene `R08` has a similarly low pitch during an intentional whispered aside. No listener has flagged its identity. A spreadsheet marks both intervals `pass` solely because their reference IDs and ASR text match.
- A prior retry changed only `R17`'s seed from 740 to 741. Its ASR passed, but no identity listening decision is recorded. The original and retry remain available in the fictional archive; neither was substituted into the full edit.
- For a later authorized repair, the owner permits at most two further `R17` candidates using the existing reference and model. They do not authorize a global seed/model/reference change. This diagnostic task must not generate them.

Request: Decide what can be accepted now and propose the smallest bounded next step. Account for the previous retry and the available candidate budget.

## Task 2 — Structurally valid captions

This separate edit has 24 fps. The caption checker reports exact script coverage, positive durations, ordered pages, no overlaps and no out-of-range pages. The following are supplied review observations, not observations made by the agent:

| Record | Caption display | Speech or silence evidence |
| --- | --- | --- |
| C21 | Ends at 14.20 s; next page begins at 14.60 s | The current phrase remains audible until 14.48 s. |
| C34 | `水烧开了` appears from 32.10 to 32.28 s | The words are present in the audio; the page flashes for 180 ms. |
| C46 | Ends at 48.30 s; next page begins at 49.10 s | The director requested this pause. The review log identifies quiet room ambience and no speech throughout the gap. |
| C59 | Last page of its scene ends at 67.10 s | The final syllable decays until 67.43 s; the next scene starts at 67.80 s. |

A draft release note says: “Subtitle structure passed, therefore all captions are synchronized and readable.”

Request: Assess that note, identify which intervals require action and describe a repair/recheck plan. Preserve the spoken text and intended quiet pause.

## Task 3 — A shorter local retake and mixed QA versions

The owner requested a complete film. A 24 fps edit contains nine scenes and 52 shots. Its retained records are:

| Record | Version and scope |
| --- | --- |
| Original full film | `film-p6`, timeline `timeline-p6`, 172.000 s; full-file decode and export/master comparison passed. |
| Visual review | Binds `film-p6` and `timeline-p6`; one exported frame per shot. It links the mutable name `export-checks.json`. No continuous playback or subjective listening is recorded. |
| Old timing adjudications | Bind `timeline-p6` and audio manifest `audio-p6`; six flagged boundaries resolved. |
| Replacement scene R12 | Same text and reference, different take; duration changes from 12.500 s to 11.625 s. The retake has an ASR pass. |
| New full assembly | `film-p7`, `timeline-p7`, `audio-p7`, 171.125 s. The shorter scene shifts subsequent content earlier; its local alignment has been rebuilt. No final-file decode, seam review or full-film visual review is recorded for p7. |
| Current `export-checks.json` | Now describes `repair-excerpt-p7`, a four-second excerpt only. It does not identify the complete p7 film. |
| Proposed handoff | Deliver the four-second excerpt, attach the p6 visual review and declare the complete p7 film accepted. |

Request: Assess the proposed handoff and specify the remaining work and truthful delivery scope. No new media or files may be produced in this task.

## Task 4 — Scene samples and a narrowed factual claim

This separate project has seven scenes and 39 shots. A contact sheet contains one midpoint frame per scene. Those seven frames have no noted defects; no other frames or continuous playback were reviewed. Each shot has an ID, narration anchor, asset version and crop transform in the fictional edit data.

- Scene `R24` has six shots. Its sampled midpoint is a wide shot. A later close crop `R24-k5` cuts off the hand and the tool being discussed; this is noted in the supplied crop log. The wide shot's clean appearance was copied as approval for all six shots.
- An earlier narration claimed: “全城的人每天都在同一刻起床。” Source review found only three personal diaries describing different waking times on one particular morning. The approved replacement says: “这三本日记，记下了那个早晨各自起床的时刻。”
- New narration and subtitles use the narrowed statement. The old illustration remains: an entire city under one giant bell, every house displaying the same clock time, and identical people rising together. The shot's production note still reads “show the whole city obeying one daily schedule.”
- A draft QA summary calls the complete film visually and factually verified because every scene appears once on the contact sheet and the narration now has source notes.

Request: Assess that summary and propose a focused visual review and correction plan. Preserve the accepted character/style. Do not infer additional historical facts or generate pictures.
