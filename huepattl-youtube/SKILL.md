---
name: huepattl-youtube
description: Use when a video is to be published on YouTube — uploading a film or a Short, writing its title, description, chapters and tags, adding subtitles, putting it in a playlist — or when a YouTube upload's texts or settings are to be prepared or checked. Drives YouTube Studio in the owner's own Chrome; the channel's details are in a local channel.md.
---

# YouTube

Publishing a video on the owner's channel: the texts first, then the upload in YouTube Studio,
step by step in the owner's own browser, each video checked before it goes public.

## The channel

Its address, languages, playlists and defaults are in **`channel.md` next to this file** — local
only, not in the public repository. Read it first; if it is missing, ask the owner and write it.

## Before uploading: the texts

One text file per language beside the videos, with marked parts: title, description, tags.

- **Title** ≤ 100 characters, the product's name first. The same video in another language is
  another upload with its own title, description and subtitles; one channel holds both.
- **Description**, what YouTube shows before "more" counts: the first two lines say what it is,
  with the words people search for. Then the links (product page in the video's language,
  source code), a compact feature list, chapters, credits, and at most three hashtags at the end
  (YouTube shows them above the title). Plain text: no bold, uppercase words as headings.
- **Chapters**: lines `0:00 …` in the description, the first at 0:00, at least three, each at
  least 10 s. Turn "Allow automatic chapters" off.
- **Credits**: say what is synthetic (voice, images) and where music comes from.
- **Tags** go into Studio's Tags field, never the description (keyword lists in a description
  count as misleading metadata).
- **Subtitles**: an `.srt` per video in its language, timed to what is spoken.
- Run the `huepattl-legal-check` skill before anything goes public: people shown, map
  attribution in every frame, third-party marks, music.

## Uploading in YouTube Studio

With Claude in Chrome (read its skill first; work in a new tab; never close the owner's tabs).
The owner is signed in; check the channel shown is the one in channel.md. The steps and the
selectors that held last time: [references/studio-upload.md](references/studio-upload.md).

1. **Already there?** Open the channel's Content list and look for the title: never upload a
   video twice. A draft or private copy of it is finished, not uploaded again.
2. **Upload**: Create → Upload videos → choose the file. The file chooser cannot be clicked;
   upload the file into the page's file input with the browser tool's file upload.
3. **Details**: title, description (replace what Studio pre-fills), playlist, audience
   ("No, it's not made for kids"), then **Show more**: tags, language of the video and of
   title and description, captions certification none, "Altered or synthetic content" as
   channel.md says, automatic chapters off, category.
4. **Video elements**: none unless asked. **Checks**: wait until "No issues found".
5. **Visibility**: as channel.md says. **Stop before Publish / Save** and show the owner what
   is filled in, unless they said to go ahead for this upload.
6. **Subtitles**: Studio → Subtitles → the video → Add language → Upload file → With timing.
7. **Short** (upright, ≤ 3 min): uploaded the same way; it becomes a Short by itself. In its
   details, link the related full video. Its thumbnail is a frame chosen in the app.
8. Note the video's link and ID in the project's notes; report them.

Do not trigger browser dialogs (`alert`, leaving the page with unsaved changes): close Studio's
upload dialog only after it saved. If the page layout differs from the reference, stop and ask.

## By the API instead

The YouTube Data API can do all of it (`videos.insert`, `captions.insert`, `playlistItems.insert`,
`status.containsSyntheticMedia`), but a new API project may only upload **private, locked**
videos until Google audits it, and the default quota (10 000 units/day, an upload 1 600, a
caption 400) allows about five videos with subtitles a day. Use it once channel.md names an
audited project; until then, Studio.

## Updates

Source: https://github.com/bjblazko/skills (MIT). When this skill loads, run once per session (the check itself limits network calls to once per 7 days; `<skill dir>` is the base directory shown when the skill loads):

```bash
r=$(git -C "<skill dir>" rev-parse --show-toplevel 2>/dev/null) || { echo "no git clone"; exit 0; }
s="$r/.git/huepattl-last-update-check"
[ -n "$(find "$s" -mtime -7 2>/dev/null)" ] && { echo "checked recently"; exit 0; }
touch "$s"; git -C "$r" fetch -q origin 2>/dev/null && git -C "$r" status -sb | head -1
```

| Result | Action |
|---|---|
| `checked recently`, up to date, or fetch failed (offline) | Continue silently. |
| `[behind N]` and `git -C <repo> status --porcelain` is empty | `git -C <repo> pull --ff-only`, tell the user in one line what changed (`git -C <repo> log --oneline HEAD@{1}..HEAD`), re-read this SKILL.md. |
| `[behind N]` with local changes, or `[ahead …, behind …]` | Do not pull. Tell the user and ask how to proceed. |
| `no git clone` | Mention once that updates come from the URL above; offer to replace the copy with a clone. |
