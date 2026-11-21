# Local ledger

Run the bundled helper with Python 3. Resolve its script path relative to this installed Skill. Always supply the same absolute workspace path and profile to the helper. Replace the example paths and username below with verified values.

```text
python3 /path/to/reddit-inbox/scripts/state.py --workspace /path/to/workspace --profile default COMMAND
```

The helper is local only. `init --account example-user` creates `.reddit-inbox/<profile>/` in the workspace with `state.sqlite`, `learn.MD` and `cases.md`. It preserves existing notes and binds the profile to one Reddit username. Call `init` only during intended setup. Installers that use a Git workspace should keep `.reddit-inbox/` ignored.

## Scan and checkpoint

1. `list --limit 0` returns the bound account and saved checkpoints. Confirm the account in Reddit and use the relevant checkpoint to determine the scan range. `list --source notifications --status new --limit 20` reads existing queue entries. Source names are `notifications`, `chat` and `requests`.
2. Use `get ITEM_ID` to check an item across sources. Use its stable incoming Reddit ID or canonical permalink as the key. Use the same key if the same item later appears in another view. Prefer a message-specific Chat link or ID over a conversation URL. Store the URL separately when it helps reopen the item. Exclude message excerpts, screenshots, tracking tokens and credentials.
3. Use `observe SOURCE` with a JSON object on standard input. An interrupted scan can still save reliable item observations using `{"items":[{"id":"comment:t1_example","url":"https://www.reddit.com/r/example/comments/post/title/example/"}]}`. Observing an existing item preserves its current handling status.
4. After fully scanning a source, include both `checkpoint` and `previous_checkpoint` in the observation. `checkpoint` is the newest stable marker covered by that completed scan. `previous_checkpoint` is the value read at start, or JSON `null` for a fresh source. A rejected checkpoint update means the stored progress changed; read it again before proceeding. For a forward-only baseline, send the marker with an empty `items` list. Save reliable observations from partial scans without moving the checkpoint.

If monitoring several posts in addition to notifications, inspect those scoped threads separately and save discovered comments using stable item IDs. Complete the notification checkpoint based on coverage of the notification list itself. Never use the notification checkpoint as proof that a post's entire comment tree was checked.

## Record handling

- `mark ITEM_ID drafted`, `mark ITEM_ID ignored`, and `mark ITEM_ID needs-user` record triage. Keep draft text in the user's review output or an explicitly authorized destination.
- `mark ITEM_ID already-replied --evidence "Visible reply link or minimal confirmation"` records an existing sufficient reply.
- `mark ITEM_ID send-pending` reserves an authorized send before the final browser click. Only a successful fresh reservation permits that attempt.
- `mark ITEM_ID sent --evidence "Outgoing permalink or minimal visible confirmation"` records the verified result. `list --status send-pending` finds items that require reconciliation even if their source list now has no new messages.
- `resolve ITEM_ID --evidence "Observed reason the previous send did not happen"` reopens a pending item for drafting only after a definitive failed or unsubmitted result. Leave uncertain items pending and report them. See [reply and verification](reply.md).
