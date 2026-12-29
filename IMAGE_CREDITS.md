# Step by Step project media

## Research methods illustration

The compact card layout follows the owner's supplied `Group 22` reference,
archived at `content/sources/step-by-step-compact-research-reference.png`.
The interview and survey thumbnails are lossless WebP crops of the owner's
uploaded reference screenshot, archived as
`content/sources/step-by-step-research-reference.png` (2130×744). Their crop
boxes are `(1790,39,2062,208)` and `(1234,38,1389,208)` respectively.

The ethnography thumbnail uses the original 1999×1500 observation photo
from the owner's Figma file (image hash
`ce724f6cff7733e44052b3b58ea427caad1c633c`), rather than a small screenshot
crop. It is the same photo visible in the supplied `Group 22.png` reference.
The original JPEG is archived at
`content/sources/step-by-step-ethnography-original.jpg`; the site uses a
1200×900 WebP conversion. The labels and layout are live HTML and CSS, using
the project's reported 5 interviews, 6 hours of ethnography, and 26 survey
participants.

## Usability testing comparisons

The comparison stills originate in the owner's Figma Portfolio file
(`necrd3Llt0N1FxG9Sh56Au`), Page 1, frames 15:572, 15:613, 15:642 and
15:666. The original viewer image-resource hashes, in before / after order,
are:

* Settings: `86a06dd198072b534a63e97743b05e11cb5f7d08` /
  `261d05774c2a6d3805f594e52da10c70d50ba624`.
* Widget: `54bfc125e185e1773e47a7c4599b2f89c84e9f7a` /
  `25f4b102bdef81311e2297fff5fd8b8d26945cdf`.
* Reminder before: `2bd98ad1b4798d3271494de85e8b3c0a6afda685`.
* Community (archived, no longer displayed): `744ae4930feb664910c540d65214ff0e4919bebf` /
  `0ce0f48c171c8fb397df2c4a3c243b0b5d38541d`.

These source screens are converted to WebP; the largest is resized to 2400
pixels wide. The before-widget and before-reminder images are top-right
details, with their full screens linked. Some Figma images are covers for
recorded prototypes. The revised reminder is the owner's original Figma
prototype video (node 15:655, video hash
`bd59168831f153c48ea01f99dd9aa1daa39b9936`), re-encoded to WebM and MP4
for playback; its poster is a frame from four seconds into that recording.

The displayed after recordings for settings and the menu-bar timer are the
owner's silent uploads, archived in `content/sources` as
`step-by-step-feedback-01-v2-original.mp4`
and `step-by-step-feedback-02-v2-original.mp4`. Each is provided in
browser-ready WebM and MP4 formats. The settings recording removes only black side bars.
The timer recording crops the top-right desktop area to match the before
image. Its paused poster adds a purple arrow pointing to the countdown; the
recording itself is unannotated.

Earlier recordings, including `step-by-step-feedback-04-original.mp4` for the
removed Together comparison, and the annotated still remain available for reference.
Regenerate the current settings and timer recordings with
`tools/render_step_feedback_videos_v2.sh`; `tools/render_step_feedback_videos.sh`
regenerates the earlier recordings and archived Together recording.
No screen or companion has been redrawn.

## Hero and walkthrough

The full-width hero and project thumbnail are illustrative composites, not a
photograph of a deployed product. Their library, MacBook, lamp and book scene
is the owner's supplied generated image, `Grok Image 2026-12-06 at 11.26.42.png`,
archived at `content/sources/step-by-step-grok-scene.png` (1792×1008).
The hero preserves that entire scene at its natural 16:9 ratio: 2400×1350 and
1600×900. The earlier Unsplash library photograph and separate Figma laptop
are not used in the current hero or thumbnail.

The scene's generated placeholder interface is completely replaced by the
owner's actual dashboard, cropped at `(210,112,1390,872)` from 2.8 seconds
into `public/assets/step-by-step-walkthrough.mp4`. The complete app is fitted
inside the existing display without changing its proportions; only the blue
desktop exterior to its rounded window is masked. The screen is mapped to
the existing display's four corners, retaining the original MacBook bezel.

The companion seated on the laptop is the owner's photographed handmade clay
model, supplied as `IMG_0769 1.png` and archived at
`content/sources/step-by-step-physical-companion-photo.png`. Its background
is isolated using the accompanying mask; its color and proportions are
unchanged. Small contact shadows seat its feet on the original upper bezel,
above the dashboard. The illustrated companion within the dashboard remains
part of the original interface. Mobile (1200×1392) keeps its existing softly
blurred bookshelf/table edge extensions.

The thumbnail (1200×1712 / 600×856) uses the same completed scene and keeps
the complete laptop and companion at their existing scale and position.
Its upper extension clones two clean rows of books from the supplied library
image, alternating the rows and mirroring selected copies to reduce obvious
repetition. The cloned bays align with the original timber uprights and
feather into its existing upper shelf boards; they contain no laptop,
interface, companion, lamp or open-book pixels. Below the original laptop
and contact shadow, one clean patch of the source desk is resized, rotated
eight degrees to continue the grain direction, and feathered into the
original tabletop. The thumbnail no longer uses blurred filler above or
below. These are illustrative background extensions, not newly photographed
or independently generated scenery. The laptop, companion and interface are
never stretched.
Regenerate all six images with `tools/render_step_library_mockup.py`
(requires Pillow and ffmpeg; no network access or obsolete scene assets).

The original 45-second walkthrough remains as the hero-composition source.
The current silent walkthrough uses the owner's `whole-frame-video.mp4`,
archived byte-for-byte at `content/sources/step-by-step-whole-frame-original.mp4`.
Its WebM and MP4 variants and 20-second poster can be regenerated with
`tools/render_step_whole_frame.sh`. The complete original frame, including
the side bars, menu bar and Dock, is retained without cropping. The footage
retains a legacy Together sidebar label, but does not demonstrate that feature.
The previously supplied walkthrough remains archived at
`content/sources/step-by-step-refined-prototype-original.mp4`.

The three storyboard and companion-sketch images are optimized WebP conversions
of the owner's `scenario1.png`, `scenario2.png`, and `companion_widget1.png`
uploads.

The affinity map and before/after screenshots are from the owner's Figma frame
(document and asset hashes documented in `content/sources/step-by-step-figma-notes.txt`).
The original before-widget screenshot and revised recording show the
upper-right desktop. The case study labels
concept sketches and prototype visuals rather than implying a launched product.

## Small Angel Rescue original homepage

The case study uses a sharper capture of the original Small Angels Rescue
homepage from the Internet Archive's February 14, 2020 snapshot, matching the
owner-provided reference. It is a top-of-page crop displayed in a decorative
browser frame. The archived-page screenshot, owner reference, capture URL and
crop details are in `content/sources/sarinc-original-homepage.json`.

### Small Angel Rescue responsive redesign

The desktop, tablet, and mobile previews are lossless, unscaled crops of
`public/assets/8e5277c5505123719979.png`, the original portfolio comparison
graphic. Crop coordinates (x, y, width, height) are desktop
`851, 144, 475, 1144`, tablet `1394, 144, 488, 1238`, and mobile
`1952, 145, 129, 1376`. The frames are decorative; each image scrolls
independently. The original graphic limits the available detail, especially
for the mobile preview; no extra resolution has been invented.
The desktop uses the same decorative browser chrome as the original-homepage
preview, the tablet frame is CSS artwork, and the phone reuses the
`ww-iphone-frame.png` overlay described below. A note identifies the
independently scrollable screens.

## Women’s Wilderness research screenshots

The revised case study reuses the owner’s existing portfolio research artifacts.
The following PNGs are lossless crops of the archived originals in
`public/assets/`; no new interface content or research results were generated.

| Cropped asset | Archived source |
| --- | --- |
| `ww-program-preview.png` | `b6560a2547215e0672c4.png` |
| `ww-competitor-preview.png` | `b6560a2547215e0672c4.png` |
| `ww-adult-programs-label.png` | `f0e8a0efff1ab7ee78c7.png` |
| `ww-courses-label.png` | `24ed8d0e0636eb0b5b6a.png` |
| `ww-filter-proposal.png` | `0b3cb56e974af9c81932.png` |
| `ww-registration-original.png` | `8d2049c5837d6846bace.png` |
| `ww-registration-proposal.png` | `8d2049c5837d6846bace.png` |

Exact crop coordinates and dimensions are recorded in
`content/sources/womens-wilderness-image-crops.json`.
The color-coded synthesis artifact, `ec39ef7f8915abbdd94e.png`, is reused
unchanged. Original full research boards remain available in the repository.

Captions distinguish original interfaces from proposed filtering and availability
changes. The proposals are not presented as implemented or evaluated outcomes.
The owner’s source copy is archived at
`content/sources/womens-wilderness-case-study.pdf`. Its GIF/video notes describe
media not included in the supplied PDF; no animations have been fabricated.

### Desk Research screen recording

- Supplied by the owner: `Screen Recording 2026-10-30 at 4.34.50_PM.mov`.
- Original SHA-256:
  `9737695238bd8dafe00506e7d737d847373ecc50e471d395a8fa46f0da0e7375`.
- Original: 3.1 seconds, 2988×1720, 120 fps, H.264, no audio.
- Website copy: `public/assets/ww-desk-research.mp4`, H.264/yuv420p,
  1494×860, 30 fps, fast-start MP4, approximately 1.4 MB. The complete
  duration is retained with no cropping, additional content, or audio.
- A VP9/WebM version, `public/assets/ww-desk-research.webm`, is offered first
  for browsers without H.264 support, with MP4 as a compatibility fallback.
  Both versions use the same dimensions, duration, and 30 fps.
- Poster: `public/assets/ww-desk-research-poster.jpg`, taken at 0.25 seconds
  from the website video.
- Embedded immediately after the Desk Research paragraph, autoplaying muted
  and looping inline, with no visible caption, pause/play button, native
  controls, or duration display. An accessible video label identifies the
  recording and its lack of audio.
- Playback has a decorative HTML/CSS Chrome-style browser frame matching
  `ww-registration-original.png`, including window dots, a tab, and an address
  bar. Its small favicon is an 18×18 crop from that reference, not an external
  asset. The chrome is noninteractive and hidden from screen readers; the
  video and its existing accessible label are unchanged.
- The Original program cards and Proposed availability label screenshots are
  stacked vertically at the same full display width as the browser screens
  above. Each original 1440×800 screenshot already contains its own browser
  chrome and address bar; the source assets are unchanged and no extra browser
  frame is layered over them.

### Mobile competitive-analysis recordings

The owner supplied these three recordings for the comparison points:

| Supplied file | Website asset basename | Placement |
| --- | --- | --- |
| `ww-list.MP4` | `ww-program-list` | Point 1: Women’s Wilderness adult-program navigation |
| `bb-tirps-list.mov` | `bb-trips-list` | Point 1: Backcountry Beauties trips list |
| `bb-waitlist.mov` | `bb-waitlist` | Point 2: Backcountry Beauties trip-to-waitlist flow |

Each website recording has a VP9/WebM version and an H.264/fast-start MP4
fallback at 600×1298 and 30 fps, plus a JPEG poster taken from that recording.
The complete visual recordings are preserved without trimming or cropping.
The original audio tracks are omitted from these silent web copies; playback
is muted, automatic, looping, and inline, with no native controls or pause button.

Organization labels sit above reference-matched iPhone frames on pale
backgrounds. Exact source hashes,
metadata, output filenames, and poster times are recorded in
`content/sources/womens-wilderness-mobile-media.json`.

`ww-iphone-frame.png` is a transparent decorative overlay extracted from the
owner's `ww-program-preview.png`. It retains that reference's silver rim,
black bezel, camera, normal white `12:37` clock, signal/battery icons, and home
indicator. The reference status bar covers the red recording badges on all
three videos. These normalized device details are decoration, **not capture
timestamps or research evidence**. The website/browser display remains live
through the transparent window; the underlying media files are unchanged.

The reference's turquoise annotation crossings were removed only from the
decorative rim using adjacent clean pixels. No website UI or research result
was redrawn. Frame geometry, source hashes, alpha-mask details, and the minimal
retained status/home strips are documented in
`content/sources/womens-wilderness-video-frames.json`.

### Data-trends synthesis table

- Owner-supplied Webflow image:
  `https://cdn.prod.website-files.com/60beeb75072e337b4bc61933/687800752955607047fa01e6_data-trend.png`.
- Local copy: `public/assets/ww-data-trends.png`, 1007×617, preserved
  byte-for-byte. No table entries, participant counts, or interpretations were
  regenerated. The supplied source itself ends partway through its final row.
- SHA-256:
  `94884cf7759dfbc3413055250fae7a0198a05e730f66e73754425ed9644d2b74`.
- Shown immediately below the color-coded synthesis figure, with a local
  full-size link rather than a runtime dependency on Webflow's CDN.
  Source metadata is in `content/sources/womens-wilderness-data-trends.json`.

### Transparent program-preview phones

- `ww-program-preview-transparent.png` and
  `ww-competitor-preview-transparent.png` are 530×905 RGBA derivatives of the
  corresponding original preview screenshots.
- Only the exterior white matte is removed. Complete green rectangles,
  including all four sides outside the hardware, are retained on the full
  original canvas. Enclosed website/browser UI and all annotation strokes
  remain pixel-for-pixel unchanged. Original reference files are unchanged.
- Source/output hashes, crop geometry, edge-alpha method, white-pixel integrity
  checks, and limitations are archived in
  `content/sources/womens-wilderness-transparent-previews.json`.
  Optional reproduction helper: `tools/prepare_transparent_previews.py`
  (Pillow 13.0.0; not a website/runtime dependency).

### Static original / proposed navigation illustration

- `ww-naming-original-still.png` and `ww-naming-proposed-still.png` use fresh
  native-3× captures of the Women’s Wilderness menu. The visible menu wording
  and order match the historical reference; they are not historical recordings.
- The proposed version changes three “Programs” labels to “Courses,” marked in
  yellow. The new phone and browser chrome are decorative. The mockup does not
  document an implemented or tested change.
- Frozen captures, hashes, and reproduction notes are in
  `content/sources/womens-wilderness-naming-stills.json`; the offline renderer
  is `tools/render_naming_stills.py`.

### Original / proposed terminology walkthrough

- Owner recording: `ScreenRecording_11-01-2026 16-47-16_1.MP4`.
  The full recording is retained at its original pace, normalized to 30fps
  with audio omitted from the published media.
- Both versions use the same black browser-chrome treatment. “Original”
  describes the unchanged website wording, not unmodified browser chrome.
- The clearly labeled proposed illustration changes homepage
  “PARTNERSHIP & CUSTOM PROGRAMS” to “PARTNERSHIP & CUSTOM COURSES,” plus the
  Adult/Youth menu headings and “All Adult/Youth Programs” submenu labels to
  “Courses.” Existing Courses FAQ labels and other website content remain.
  This is not evidence of a live implementation or follow-up usability test.
- `ww-naming-yellow-comparison.webm`, `.mp4`, and `-poster.jpg` include both phones
  and their labels in one 1000×956 canvas. Every frame holds both views at the
  same point in the recording; they cannot drift independently.
- Hardware comes from the unchanged `ww-iphone-frame.png` reference overlay.
  Only its retained status/home display strips are normalized to black.
  The decorative 12:37 status clock is not recording-time evidence.
- Final output hashes, timing, geometry, and working-input hashes are in
  `content/sources/womens-wilderness-naming-comparison.json`.
  Source hash, font URL/hash, per-frame edit tracking, and pixel-conservation
  checks are in `content/sources/womens-wilderness-naming-media.json`.
  Reproduction uses `content/sources/render-womens-wilderness-naming.py`
  for the edited pair, `tools/highlight_naming_changes.py` for the tracked
  yellow rectangles, and `tools/compose_naming_comparison.py` for the single
  frame-locked comparison. These are offline tools, not runtime scripts.
- Prominent yellow rectangles mark only newly changed “Courses” words,
  following their motion, menu reveals, and viewport clipping. Existing
  Courses FAQ labels and foreground text pixels are unchanged. Style,
  per-frame geometry, source hashes, and invariants are in
  `content/sources/womens-wilderness-naming-highlights.json`.
  The earlier unhighlighted comparison files remain unchanged.

### Original Adult results and proposed Hiking filtering

- Owner screenshot: `Screenshot 2026-11-01 at 5.01.24_PM.png`, SHA-256
  `d114ef437e0ff8a22e1d8ccb1dfd033ce735f654f5ecd4cb8e5730fd56c9796c`.
- `ww-filter-original.png` is an unchanged-pixel, lossless website-only crop:
  `[2,240,3022,1800)`, 3020×1560. Mac menu, Chrome tabs/profile/address controls,
  browser edges, desktop wallpaper, and Dock are excluded.
- Both Original and Proposed panels use the same browser frame, with the
  address `womenswilderness.org/programs/`.
- `ww-filter-hiking.webm`, `.mp4`, and `-poster.jpg` illustrate a proposed
  combined filter interaction. Yellow rectangles outline All Adult, Hiking,
  and the existing Adult filter label using a consistent #FFDA00 outline.
  The already-selected Adult label and All Adult row are highlighted from the
  first frame. Adult's original screenshot glyphs remain unchanged; Hiking's
  `content/sources/womens-wilderness-windsor-hiking-label.png` raster uses the
  source Programs page's Windsor Roman 500, 24px style (24px line-height,
  normal style/letter-spacing), scaled 2× to match the screenshot. Each chip
  has its own × affordance inside the yellow outline. The proposed view removes
  “(Remove Filter)” throughout; the
  Original screenshot remains unchanged.
  The full-size animation link opens the VP9/WebM version, which was verified
  to play directly; the embedded browser player retains MP4 as a fallback.
  The Adult and Hiking criteria are multi-selected; selecting Hiking removes
  the film event and reflows the original adult hiking card into the first
  results slot. All event imagery, titles, dates, audience, locations, and
  prices are actual source screenshot pixels. No event content is invented or
  retyped.
- Only pointer/selection cues, yellow outline rectangles, close affordances,
  and the Hiking selection label are synthesized. The licensed font file is
  not bundled; the rendered transparent Hiking-label raster and its exact
  computed source style are documented in the animation provenance. There is
  no selection checkmark or plus sign between filter labels. The animation is
  silent, 1510×780, 30fps, 270 frames/9 seconds, with a seamless return to its
  proposed starting state. Poster shows the single-result state at 5.4 seconds.
- The Original PNG retains the screenshot's embedded Display color profile.
  After raw-pixel conservation checks, proposed frames are color-managed to
  sRGB, then explicitly encoded as BT709 limited-range video. The poster is
  tagged sRGB. This preserves visual colors rather than misinterpreting the
  screenshot's wide-gamut RGB values.
- Source/output hashes, crop and animation geometry, timing, and pixel
  conservation proofs are in
  `content/sources/womens-wilderness-filter-animation.json`.
  Reproduction: `tools/render_hiking_filter.py` (Pillow, NumPy, ffmpeg;
  no network, application dependency, or runtime script).
# Portfolio link-preview image

`public/assets/sheena-chan-social-preview.jpg` combines the existing
owner-supplied homepage photograph (`28f837a14e625e87e471.jpg`) with portfolio
typography and colors on a 1200×630 canvas. It is used only in share metadata;
the visible homepage photo and layout are unchanged. Reproduction:
`tools/render_social_preview.py` (Pillow and system DejaVu Sans).

### Women’s Wilderness closed-registration screenshot

`ww-closed-registration.png` is the original mobile screenshot from the owner’s Figma Portfolio frame (node 71:720). The gold highlight is applied in CSS; the image itself is unaltered.

The comparison screenshots `ww-categories-womens.png`, `ww-categories-backcountry.png`, and `ww-waitlist-backcountry.png` come from the owner’s Figma Portfolio frame (node 71:720). Their original embedded captions and exterior margins were cropped; the phone screenshots are otherwise unchanged. Gold callouts are added in CSS.

The `ww-program-preview-yellow.png` and `ww-competitor-preview-yellow.png` derivatives replace the original teal annotation strokes with sharper 6px gold outlines inside the same rectangle bounds. Rebuild them with `tools/prepare_yellow_comparison_highlights.py`; the original transparent screenshots remain unchanged.
