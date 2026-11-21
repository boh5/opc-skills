# Reply and verify

Open the exact parent comment or Chat conversation. Check the visible account, recipient or parent, latest incoming message and whether the user already answered it. An outdated approval may need reconsideration if new context materially changes the reply. Honor the applicable host confirmation rules. An uncertain match or an unaccepted request is a review item rather than a send target.

With persistent state, use the stable incoming message or comment key and reserve `send-pending` immediately before the final click. A failed or duplicate reservation stops the send for that item. After clicking, find the posted reply under the right parent or in the right Chat, from the expected account. Use the outgoing permalink if available, or record a short description of the visible confirmation. Only then mark `sent`. A draft in the text box or disappearance of the composer is insufficient verification.

For an ambiguous result or a previous `send-pending` item, reopen the correct thread and reconcile before any further attempt:

- The intended reply is visible. Mark `sent` with its link or visible evidence.
- A sufficient reply by the same account is already visible. Mark `already-replied` with its link or visible evidence.
- The previous action is definitively confirmed to have failed or not to have been submitted. Resolve the pending item with the reason. Any retry still needs applicable authorization.
- Success cannot be determined. Keep `send-pending` and tell the user what remains uncertain.

If the current request is a one-time authorized send without a persistent workspace, apply the same live pre- and post-checks. Report an ambiguous result before considering another attempt.
