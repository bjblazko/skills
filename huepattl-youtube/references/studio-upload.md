# Uploading in YouTube Studio, step by step

As it worked on 2026-12-12 (Studio in German; the labels below are German with English in
brackets). Studio changes its layout now and then: find elements by their label, not by position.

## Limits of the browser tools

- **The video file**: Claude in Chrome uploads at most ~10 MB per call. A film is larger, so the
  owner drags it into the upload dialog (or chooses it there); everything after that is
  automated. Put the files in one folder with plain names (`1 DE Video.mp4`, …) and open it in
  Finder for them.
- **Subtitles** (`.srt`, a few KB) upload through the page's hidden `file-input` directly.
- **Statements in the owner's name** — "Verwendung von KI" (altered or synthetic content) —
  are the owner's decision. Without their answer in chat the safety check refuses the click;
  once they have said it ("KI ja"), clicking their answer went through. Read it back
  (`aria-checked`) before going on.
- **Clicks time out** ("renderer may be frozen") after a file was dragged in from Finder,
  while screenshots and JavaScript still work: fill the dialog through the page instead —
  `el.focus(); document.execCommand('selectAll'); document.execCommand('insertText', false, text)`
  for title and description (Studio sees real input events), `.click()` on the
  `[role=radio]` / `[role=checkbox]` whose label matches, `#toggle-button` for "Mehr anzeigen",
  tags typed with insertText then an Enter keydown on the Tags input, the language through
  `ytcp-form-language-input ytcp-text-dropdown-trigger` and its option, `#next-button`,
  `#done-button`. A fresh page takes clicks again.
- A dialog closed before publishing leaves a **draft** ("Entwurf bearbeiten" in the list),
  with everything kept; the advanced section must be shown again to see its fields.

## The upload

1. `https://studio.youtube.com/channel/<channel id>/videos/upload?d=ud` opens the dialog
   (or Erstellen [Create] → Videos hochladen [Upload videos]). The owner drops the file.
2. **Titel** [Title]: the field holds the file name; select all (Cmd+A) and type.
3. **Beschreibung** [Description]: click and type the whole text; hashtags at its end open a
   suggestion list — click beside it to close (not Escape, which may close the dialog).
4. **Playlists** → "Playlists auswählen": tick the playlist; a new one through "Neue Playlist"
   at the list's foot (title, description, visibility) — it is ticked once made. "Fertig".
5. **Zielgruppe** [Audience]: "Nein, es ist nicht speziell für Kinder".
6. "Erweiterte Einstellungen anzeigen" [Show more]:
   - Bezahlte Werbung [Paid promotion]: Nein.
   - **Verwendung von KI**: the owner clicks (see above).
   - **Tags**: type them comma-separated, ending with a comma (each becomes a chip).
   - **Automatische Kapitel** [Automatic chapters]: untick "Automatisch generierte Kapitel
     zulassen" when the description has chapters.
   - **Videosprache** [Video language]: open the list, choose the language (e.g. "Deutsch").
   - Lizenz [License] and Kategorie [Category] come from the channel's defaults — check them.
7. "Weiter" three times: Video-Elemente, Vorabprüfung [Checks] (wait for "Keine Probleme
   gefunden"), Sichtbarkeit [Visibility].
8. **Sichtbarkeit**: Öffentlich [Public] → "Veröffentlichen" [Publish]. The next dialog gives
   the link (`https://youtu.be/<id>`); "Schließen".

## Subtitles

1. `https://studio.youtube.com/video/<id>/translations` → "Untertitel bearbeiten" (for the
   video's language). YouTube may already show its own automatic transcript.
2. ⋮ → "Datei hochladen" → "Mit Zeitangabe" [With timing]: do not press Weiter (it opens the
   system's file chooser); upload the `.srt` into the hidden `file-input` instead. The cues
   appear; times show as seconds:frames.
3. "Veröffentlichen" → "Untertitel für <Sprache> veröffentlicht".

## A Short

The same upload with an upright file ≤ 3 minutes; Studio files it under Shorts by itself
(its link is `https://youtube.com/shorts/<id>`). The upload dialog has no related-video field:
afterwards open `https://studio.youtube.com/video/<id>/edit`, **Ähnliches Video** [Related
video] in the right column → choose the full video in the same language → "Speichern".
