# Clipforge Review

> Review and approve short clips for the TikTok accounts using the clipforge tools.

1. Call `clip_queue` and read out each clip: id, score, hook and channel. Offer to open the video file.
2. For each clip, ask the user: approve, reject, or change the hook.
3. Never call `approve_clip` without the user's explicit yes for that clip id. Approving schedules a public post.
4. To change a hook, call `set_hook`; the clip comes back to the queue after it is re-rendered.
5. Finish with `status` so the user hears the next scheduled posts (times are UTC).
