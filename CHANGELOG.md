# Kinect VMD Polish changelog

Formerly VMD Fixer (renamed v1.63.0). Entries below v1.63.0 use the old name.

Overnight run plus continuation, 2026-12-27. Started from v1.8.2 (kept untouched at
`../fix-vmd-gui-v1.8.2.py`). Every version below has a snapshot file in
this folder; roll back by copying any of them over `kinect-vmd-polish.py`
(named `fix-vmd-gui.py` before v1.70.1).

Bug-hunt run, 2026-12-27: v1.60.1-v1.60.28, no new features.
Adversarial testing only (edge/corrupt inputs, feature combinations,
GUI under Xvfb, fuzzing, four independent read-only probe passes),
every fix snapshotted with repro and evidence below.

Test material: `gg.vmd` (901 frames, walk-to-PC departure ~548),
`justwokrplsidecanymore.vmd` (977 frames, freeze ~130–325, manual trim
326–740), `R1N4___Ntest.pmx` (ankle height 1.005). Every version was
compiled and run headless on both captures (gg: frames 0–547, foot lift
1.2, floor −0.95; other: frames 326–740, foot lift 4.5, floor 0.3; each
also with dynamic foot-lock), outputs re-parsed, frame counts and foot
heights checked. From v1.13.0 the GUI was also smoke-tested under Xvfb
(open, cut, undo, preset, model load, save, zoom/pan/hover).

## v1.72.0 — Linux .deb + docs (Ryan, 2026-12-28)
- Feature build packaging the evening's work: Debian package
  (packaging/build-deb.sh, CI builds and attaches .deb on
  every release), dependencies listed, command-line install
  instructions for Linux and Windows, letter-suffix
  automated-release convention documented.

## v1.71.1 — graph legend + help (Ryan, 2026-12-28)
- Graph now has an on-canvas legend (center, left/right
  foot, floor, frozen, cut) and Help > Reading the graph
  explains lines, contact bars, bands, and what good looks
  like. In-app explanation was too vague (Ryan).

## v1.71.0 — batch folder + drag-and-drop (Ryan, 2026-12-28)
- File > Batch clean folder: cleans every .vmd in a folder
  (skipping _fixed outputs) with current settings.
- Drag-and-drop onto the window (Windows): one .vmd loads,
  several offer batch clean, .pmx loads as model.
- Evidence: py_compile + --selftest pass; Xvfb smoke +
  batch_fix on two dance-capture copies both produced
  outputs. Drag-drop itself needs Ryan's Windows test.

## v1.70.6 — stable rollup (Ryan, 2026-12-28)
- Stable release rolling up the 1.70.5.x test series:
  dark theme, OLED black theme, theme persistence fix,
  updater environment/relaunch fix. Back to main patches;
  new features land in 1.71.

## v1.70.5.4 — updater proof test (test, Ryan, 2026-12-28)
- Theme persistence fix: config sanitizer was dropping
  theme/dark_theme on load, so the choice never stuck.
- Exists so the update from 5.3,
  run by the fixed helper, proves or disproves the env fix.

## v1.70.5.3 — updater env fix (test, Ryan, 2026-12-28)
- Real relaunch bug: PyInstaller onefile env vars (_MEIPASS
  etc.) inherited through the helper batch made the new exe
  look for python312.dll in the old process's temp dir.
  Helper now strips _MEI*/_PYI*/PYINSTALLER* from the
  environment and clears them in the batch before relaunch.
  The 5.1 delay was not the fix; 5.2 update hit it again.
- Evidence: py_compile + --selftest pass. Ryan's update
  test from 5.2 pending; note 5.2's helper still has the
  bug, so updating TO 5.3 may error once on relaunch, and
  the update after that is the clean test.

## v1.70.5.2 — OLED black theme (test, Ryan, 2026-12-28)
- Theme is now Light / Dark / OLED black radio in Options,
  remembered; old dark_theme setting migrates to Dark.
  OLED palette is true #000000 background for OLED displays,
  picked manually (panel type is not reliably detectable).
- Also the first update run by the fixed relaunch helper
  (1.70.5.1's), since 1.70.5's old helper ran the 5.1 update
  and hit the DLL error again.
- Evidence: py_compile + --selftest pass; Xvfb theme cycle
  dark #1e1e1e / oled #000000 / light #f0f0f0 verified.

## v1.70.5.1 — updater relaunch race fix (Ryan, 2026-12-28)
- Dark theme paint fix: labels/scroll area/entry fields were
  staying white (invalid option aborted label repaint).
- Update helper now waits 2s after the old process exits
  before swapping/relaunching, and retries the move until it
  succeeds. Fixes the one-time PyInstaller temp DLL error
  Ryan hit auto-relaunching into 1.70.5 (manual launch fine).
- Evidence: py_compile + --selftest pass. Ryan's update
  test from 1.70.5 pending.

## v1.70.5 — dark theme (test update, Ryan, 2026-12-28)
- Options > Dark theme toggle, remembered between launches.
  Walks every widget and repaints from a palette; graph canvas
  already dark in both themes; severity colors unchanged;
  status line neutral color theme-aware.
- Pushed as the first real test of the in-app updater:
  1.70.4 installs should offer 1.70.5 on launch / Help >
  Check for updates and self-update.
- Evidence: py_compile + --selftest pass; Xvfb GUI smoke
  toggled dark (#1e1e1e) and back to light, cfg persisted.
  Ryan's 1.70.4 offered the update on launch, downloaded and
  swapped; auto-relaunch hit a PyInstaller temp DLL error
  once, manual launch opened v1.70.5 fine (screenshot).
  Helper relaunch delay fix candidate for 1.70.5.1.

## v1.70.4 — in-app updater via GitHub Releases (Ryan, 2026-12-28)
- Help > Check for updates, plus a quiet check 2s after launch
  that only speaks up when a newer release exists. Checks
  Ryan10123/kinect-vmd-polish latest release, downloads the
  Kinect-VMD-Polish.exe asset, verifies size + SHA-256 against
  GitHub's asset digest, then a helper batch waits for the app
  to exit, swaps the exe, and relaunches. Settings in AppData
  are untouched. Running as a script points at the release
  page instead of self-replacing.
- Workflow: tag push builds exe + installer and publishes a
  GitHub Release with the update asset. Installer script
  version synced (was stale at 1.70.1).
- Evidence: py_compile + --selftest pass; updater logic unit
  check (version compare, download verify, hash-mismatch
  refusal deletes partial). Published 2026-12-28 as first
  public release at github.com/Ryan10123/kinect-vmd-polish
  with AI disclosure ("vibecoded"); Actions build succeeded
  (54s) after utf-8 + PowerShell quoting workflow fixes;
  assets Setup exe 13.1 MB, portable exe 11.5 MB, .py.
  fetch_latest_release verified live against the release
  (version, size, sha256 digest). Old-releases archive
  pre-release added (126 versions v1.8.2-v1.70.3 zip).
  Ryan's install + in-app update test pending.

## v1.70.3 — efficiency + honest no-model verdict (Ryan, 2026-12-28)
- Ryan: UI sluggish as features accumulated; Barefoot tick took
  ~1s to register; verdict said "No feet under the floor" from
  the start with no model to measure from.
- Verdict: without a model it now says "Load a model to check
  feet against the floor" and does not count under-floor frames
  against an assumed sole. With model+motion loaded it
  calculates immediately on either load.
- Barefoot toggle defers re-measure+redraw one event-loop tick
  (tick paints in ~1ms in smoke test); rapid double-toggle only
  re-measures once. Slider traces coalesce redraws (50ms).
  Parsed source VMD cached by path+mtime+size instead of
  re-parsing per verdict/Auto/preview call.
- Algorithm: hip FK sorted-key cache (237k sorts removed),
  _clean_quat fast path, exact-frame _interp_pose hit,
  despike sign-align once, foot-lock smoothing via triangular
  prefix-sum convolution.
- Evidence: dance capture sole-context 4.9s -> 2.1s; fix()
  output byte-identical (sha256 04e0252b...) before/after;
  py_compile + --selftest pass; GUI smoke under Xvfb (no-model
  verdict text, model-load verdict, barefoot toggle timing).
  Windows/MMD test still Ryan's.

## v1.70.2 — Auto stands the model up straighter (Ryan, 2026-12-28)
- Ryan: forced foot plants with bent knees read as crouching and
  the legs twitch; the model should stand up more to correct.
  Auto center-lift scoring now penalizes planted leg extension
  (hip-to-IK-target distance / leg reach) below 0.93 at weight
  2.0, plus a light 0.5 penalty past 0.995 so it does not trade
  crouch for knee-lock popping.
- Evidence on the 2026-12-28 dance capture: Auto center moved
  from -0.5 (Walter) / -0.8 (Miku V4X) to 0.0 for both, at
  smooth 4 / despike 0.2 / foot-lock. Hover rises (Walter
  7.1% -> 12.4% of planted frames over 0.1) — the accepted
  tradeoff for straighter legs.
- Precise Auto smoothing steps up one earlier per jitter level
  (0.003/0.008/0.016 -> 2/3/4) so Kinect jitter does not read
  as leg twitch; Classic and Gentle thresholds unchanged.
- Selftest updated: a body captured low now gets a positive
  Center suggestion instead of exactly 0. py_compile +
  --selftest pass. Windows/MMD test still Ryan's.

## v1.70.1 — app icon, script renamed to match the app
- Icon: Lucide "footprints" (ISC License, lucide.dev), white on
  teal — not AI-generated, not unlicensed stock. Embedded in the
  GUI window; .ico/.png + LICENSE-icon.txt ship in the installer
  kit; credit in Help > About and README.
- Main script renamed `fix-vmd-gui.py` -> `kinect-vmd-polish.py`
  (snapshots from v1.70.0 on use the new name; older snapshots
  keep the old name as history). Installer kit, build.bat and
  the GitHub workflow updated to match.
- One-click Windows build: double-click `build.bat` — runs the
  selftest, builds the exe with icon via PyInstaller, then the
  Inno Setup installer if Inno Setup is installed; clear error
  and pause if Python/PyInstaller/Inno Setup is missing.
- Evidence: py_compile, --selftest, GUI smoke under Xvfb (icon
  loads), CLI both captures (gg 6387, justwokr 4922 bone
  frames), foot-lock+barefoot R1N4 (6387) and Honey Whip on
  sexy__i_think (5019), five-VMD regression. Windows build and
  MMD playback unproven here — Ryan tests.

## v1.70.0 — selectable Auto algorithms (Classic / Precise / Gentle)
- Selector in the pinned Auto bar and Options menu, persisted.
  Classic = the exact pre-1.70 heuristics, so old behavior is
  one click away. Precise (default) and Gentle are new.
- Precise foot lift: median of planted frames only, 2 decimals
  (gg 1.34 vs classic 1.3; swing frames no longer pull it).
  Precise thinning: largest thin whose dropped-frame
  interpolation error (95th pct, center+feet) stays <= 0.06 —
  justwokr thins 1, not 3 (p95 error at thin 2 already 0.063).
  Precise smoothing adds step 4 for very noisy captures
  (sexy__i_think jitter 0.019). Precise despike drops to 0.2
  when many glitches; floor margin 0.02 vs 0.05. Precise end
  extends a short way to last real activity (sexy 1279->1314,
  freeze starts 1315) but never re-includes walk-to-PC
  (gg stays 548).
- Gentle: foot lift capped at 2.0, smoothing max 1, thinning
  max 2, despike threshold 0.5.
- Evidence (Xvfb, all five VMDs x three algorithms, model
  loaded): gg precise end 548 raise 1.34 thin 3; justwokr
  precise thin 1 despike 0.2, gentle raise 2.0; sexy precise
  end 1314 smooth 4; cleaned outputs gg_fixed_r1n /
  miku-capture-final-v3 suggest raise 0.04 / 0 (idempotence).

## v1.69.11 — GUI polish fixes
- Verdict/graph now redraw when Spike repair, Center stabilize,
  Loop fade or Smart thinning change (traces were missing).
- Pinned bar under the scroll area: verdict + Auto algorithm +
  Auto (all) + Save always visible, not below the fold.
- Start/End value boxes clamp to the live slider range (was
  hard-coded 976; longer motions could not be typed past it).
- Settings dialog initializes from current sliders (Save used
  to silently revert Foot lift/Floor/Show guide); Escape
  closes, Enter applies (Auto dialog too, and 250.0 accepted).
- Advanced settings persist across launches (speed, stabilize,
  loop fade, despike, mirror, smart thin, linear interp, strip
  single, rename model) with sanitized ranges.
- Auto buttons with no motion say "Open a motion file first"
  instead of suggesting Floor 0.3 / "looks right".
- Header shows basename only (long C:\Users\... paths clipped
  the controls). End < Start verdict is red, not green.
- Presets: empty preset applies neutral settings; blank/(none)
  name warns; delete asks; rename same-name no-op, (none)
  reserved. Failed model load clears saved last_model; failed
  Barefoot re-measure warns old geometry still in use.
  Load-note cuts clamped to the motion.
- Evidence: Xvfb GUI smoke (traces redraw, invalid-range
  verdict, Settings save preserves sliders 3.3/1.1), selftest.

## v1.69.10 — core pipeline fixes
- Frozen detection checks tracked-bone stillness (arms/legs/
  torso rotation + IK height): gg arm-gesture sections
  355-378 etc. no longer deleted as frozen; genuine freezes
  kept (gg 600-900, justwokr 129-325/865-976, sexy 0-199 and
  1315-1543; cleaned outputs none).
- Smoothing/despike/loop-fade compose in order despike ->
  smooth -> loop (each used to read the original; last won,
  leaving double bumps / discarded smoothing).
- Thinning always emits segment first/last frames (cuts and
  frozen removals no longer interpolate across the splice;
  gg cut 101-110 thin 4 splice error ~0.90 -> hard cut).
- hip_positions interpolates sparse chain/grant bones like the
  sole simulation (single-key groove offset was invisible).
- Foot-slide XZ lock gates on planted, not on nonzero
  correction (planted skating foot at exact height got none).
- Morph/IK tail state inside cut/frozen sections carries to
  the splice frame. Mirror swaps English L/R morph names
  (Wink/WinkRight etc.). Speed remap rounds half-up (speed
  2.0 kept frame 0 instead of dropping the first pose).
- Evidence: selftest, five-VMD x plain/R1N4/Honey Whip
  regression, frozen-run listings per file.

## v1.69.9 — PMX/CLI/settings-note fixes
- PMX additional UVs are vec4: vertex skip 32+16*addUV (was
  8; any model with addUV >= 1 failed to load). Header index
  sizes validated. Flip morphs actually apply; group morph
  diamond sub-morphs accumulate (cycle-safe ancestor stack).
- Barefoot picker: "Shoes on"/"Boots on" no longer picked as
  shoes-off; unrelated "Camera height" no longer a barefoot
  companion; heels/sandals/sneakers/footwear recognized.
  Barefoot estimate never lowers the sole. IK-direct height
  morphs count into sole shift. NaN leg reach guarded.
- Append normalizes extra motion to start at its first frame
  (no dead gap). Settings notes complete (barefoot/model/
  ankle fields in batch + CLI notes), CR cannot forge a note
  key, `end: full` loads. parse_cuts rejects 10--5 / 1_0-20.
  Output basename capped 200 bytes; dangling symlink not
  handed back as free output path; atomic write preserves
  file mode (new files 0666&umask, not mkstemp 0600).
- Evidence: selftest with new regressions, five-VMD test.

## v1.69.8 — foot-lock iterates to convergence (deep sections)
- Bug: the ±1.5 foot-lock correction cap plus the 0.0 dynamic
  clamp could silently leave a deep section under the floor in
  a single pass from a raw capture. Ryan's leg-lift capture,
  frames ~198–607: IK pinned at y=0.0 after the capped
  correction, soles ~0.45 under, ~90% under in that quarter.
  Re-running foot-lock on the output fixed it, because the
  second pass started within the cap — a one-pass tool must
  not need two passes.
- Fix: foot-lock now measures the residual against the actual
  emitted offset (target vs clamped y + lift + correction,
  dynamic clamp included at every call site: save, verdict
  simulation/Auto, graph preview) and iterates capped,
  smoothed residual passes until convergence on sustained
  sections (runs of ≥4 planted frames with same-sign residual
  >0.02, up to 32 passes, damped 0.95). Isolated 1–3 frame
  dips keep the cap — fully correcting a glitch would spike
  the foot; despike owns those. Any residual left over
  (>0.05) is counted and the verdict warns with the usual
  percent severity ("planted frames hit the foot-lock
  correction limit (N, P%, worst W)", EN+JA) instead of the
  old silent under-floor section.
- Numbers (Honey Whip, Ryan's settings: lift 0, floor 0.2,
  smoothing 3, thinning 3, Center +0.12, foot-lock on;
  regression file derived from his
  sexy__i_think_fixed_Miku_Honey_Whip_Crime.vmd with the
  198–607 IK shifted 1.7 deeper to reproduce the raw state):
  section planted soles one pass before: median −0.433,
  100% under. After: median −0.000, 3.0% under, MAE 0.005 —
  the same result the old code needed a second pass for.
  Ryan's file as-is: 1.3% under overall, median +0.001.
  Both captures × both models also improved vs v1.69.7
  (gg under 3.2→2.6% Honey / 4.6→4.2% R1N4; other capture
  50.8→15.9% Honey / 43.4→14.3% R1N4, medians ~0.000).
- Evidence: --selftest passes (new: sustained y=−2.2 section
  converges to target in one pass with zero cap-bound;
  isolated dip stays capped and is reported cap-bound);
  headless both captures × both models plain + foot-lock
  re-parsed (gg 6,387/last 547, other 4,922/last 414);
  Ryan's file one-pass fix 4,898 records/last 1279 re-parsed;
  Xvfb GUI (deep regression + Honey Whip, foot-lock on):
  title v1.69.8, verdict no longer under-floor (hover 18%
  minor from other sections, net offset shown).

## v1.69.7 — settings note (.txt) is properly optional
- It was half-optional: Options > Write settings note existed
  but reset to on every launch, was missing from the Settings
  dialog, and the CLI never wrote one. Now: persisted
  `write_note` setting (default on, preserving behavior),
  toggle in Settings ("Write a settings note (.txt) beside
  each saved motion", EN+JA) and Options menu, saved
  immediately on toggle. Applies to GUI save and batch.
- CLI now writes the note too, following the saved toggle;
  `--no-settings-note` suppresses it for one run.
- Evidence: --selftest passes (new: CLI note written by
  default, suppressed by flag and by saved write_note=false,
  sanitize/default cases); headless gg 6,387/last 547 with
  note, other capture 4,922/last 414 with
  --no-settings-note and no note; Xvfb GUI: default on,
  toggle off persisted immediately, Settings dialog label
  present, relaunch restored off.

## v1.69.6 — Center lift dead zone removed (foot-lock)
- Root cause: with dynamic foot-lock on, the internal reach
  drop was `max(0, needed + min(center_lift, 0))`, so net body
  offset stayed pinned at `-needed` for every Center lift in
  [-needed, 0] — the slider silently did nothing there, and
  positive lift was offset by the deficit. Ryan's verdict sat
  at 35% under-floor no matter where he put Center lift under
  ~0.4 (planted soles are also pinned by the IK target, so
  Center lift alone cannot raise them; the verdict advice now
  says so and points at Barefoot/model match and
  smoothing/thinning instead).
- Fix: net body offset is now `center_lift - needed` with
  foot-lock on — the drop always applies and Center lift adds
  on top, so every slider move shifts the body in the verdict
  simulation and the saved file identically. Auto center
  searches the slider range directly (gg+Honey Whip now
  suggests Center -0.30, net -0.96, same net as before).
  NOTE: saved presets/notes with foot-lock + negative Center
  lift now drop that much further than before; re-run Auto
  center to recalibrate.
- Verdict line now appends the net body offset (Center lift
  plus foot-lock drop) so moves are always visible even when
  the under/hover percent is IK-pinned.
- Sweep (gg, Honey Whip, needed 0.656): before, Center
  -0.66/-0.4/0 all net -0.656, under 1.4%, hover 10.6%;
  after, nets -1.316/-1.056/-0.656, hover 0.0/1.7/10.6%.
  Center +0.4: net -0.256 both, hover 79.4%.
- Evidence: --selftest passes (new no-dead-zone regression);
  headless both captures x both models plain + foot-lock
  re-parsed; Xvfb GUI verdict shows net offset moving with
  the slider (-1.32 / -0.66 / -0.26 at Center -0.66/0/+0.4).

## v1.69.5 — GUI/settings bug hunt: wrapping, geometry, modal
Confirmed-bug fix run (no new features), group 3 of 3.
- Barefoot hint had a fixed wraplength=1000 and clipped at the
  900px minimum window; the model label's barefoot note clipped
  in its 249px column at 1280 wide. Both now wrap to the actual
  header/column width, and the model filename truncates instead
  of the note. Verdict text wraps too.
- Geometry: opening/closing on a smaller screen permanently
  destroyed the saved geometry (the clamped restore was saved
  back), and a fresh idle launch froze the responsive default
  as saved geometry. Only an actual change from the opening
  baseline (user resize/move) persists now.
- Non-modal Settings silently reverted header changes (Easy
  toggle) made while it was open. Settings is modal (grab) now.
- Slider resolution 0.1 snapped saved values (raise 1.25,
  floor -0.35, center 0.35) on relaunch, disagreeing with the
  file; resolution is 0.01 now. Preset/config/note ranges
  beyond the sliders (smooth 30, thin 1000) snapped in the
  scale widget and persisted silently on close; ranges now
  align with the sliders and clamp consistently where the
  clamped value is shown. CLI flags keep the wider fix()
  ranges.
- Easy mode still answered advanced shortcuts (Ctrl+B batch,
  Ctrl+Z/Y cut undo/redo, Ctrl+click graph cuts). They are
  disabled in Easy; Ctrl+O/Ctrl+S still work.
- Settings dialog path label had no wrap (overflowed small
  screens) and was untranslated in Japanese. It wraps at
  420px and translates ("設定ファイル:").
- A corrupt current settings file ignored an intact legacy
  backup; load now falls back to the legacy file and heals the
  current location (broken file kept as .bak). A directory at
  the settings path is never renamed away.
- Barefoot popup ignored Esc/Enter. Both dismiss now, honoring
  "Don't show again".
Evidence: py_compile + --selftest pass (new regressions:
preset/config range clamps, corrupt-current legacy fallback,
settings-path directory). Xvfb GUI checks with isolated
config: at 900 wide the hint wraps to 868px inside the 884px
header and the model note wraps in its column (249px at 1280,
filename truncated, note intact); verdict Center +5 foot-lock
red "hover 100%, median +4.79", Center -1.19 off no longer
red-hover, first capture shows planted under% instead of
green; fresh idle launch leaves geometry_saved false, a user
resize persists 1000x700, seeded 1600x1000 on a 1280x800
screen survives an idle close and updates on user resize;
seeded raise/floor/center 1.25/-0.35/0.35 survive relaunch
and close, smooth 30/thin 1000 show and persist clamped
4/10; Easy Ctrl+Z/Ctrl+B do nothing and work again in
advanced; Settings holds the grab, path label wraps and
shows Japanese; popup Esc dismisses and persists
don't-show, Enter dismisses. Snapshot saved (118 total),
installer kit updated to 1.69.5 and re-zipped, copies
byte-identical.

## v1.69.4 — CLI/naming/PMX bug hunt: no silent ignores
Confirmed-bug fix run (no new features), group 2 of 3.
- --barefoot without --model was silently ignored, including
  via a preset. Now the same clean error as --foot-lock.
- A non-PMX or empty --model was silently ignored while the
  output still got tagged with its name. Now a clean error
  ("not a PMX model with ankle bones"), no output, no tag.
- Flags without an input (--stats/--preset/--barefoot/--force
  alone) launched the GUI and ignored the flags; --stats and
  --selftest ignored extra arguments. All are clean errors
  now; bare no-argument launch still opens the GUI.
- An explicit CLI output silently overwrote existing files,
  including the model file and settings.json. Existing output
  now needs --force; the model and settings paths are refused
  even with --force (verified by hash/content unchanged). The
  settings note (*_settings.txt) numbers itself like outputs
  instead of silently overwriting.
- Barefoot morph picker: "Boots color" was a false positive,
  "Barefoot (socks too)" was rejected by the socks exclusion,
  and a generic position-adjust companion beat an explicit
  "Barefoot height" listed after it. Color morphs are excluded
  (unless they also remove), socks/stockings only exclude when
  no explicit barefoot/shoes-off phrase is present, and height
  companions rank explicit barefoot-height above generic
  position adjustment. Real models unchanged: R1N4 Shoesoff
  sole -0.311, Honey Whip Boots off + Barefoot height 0.036.
- Model-name sanitizer stripped bare trailing numbers
  ("Model 39" -> "Model", "Miku_2024" -> "Miku"); only
  version-like vX.Y and _EN strip now. DEL and bidi/format
  control characters are stripped.
- Preset import: names colliding after stripping silently
  overwrote, duplicate JSON keys kept the last, and importing
  settings.json created junk presets from its nested dicts.
  All three are clean errors that import nothing.
Evidence: py_compile + --selftest pass (new regressions for
sanitizer, morph decoys, preset-import validation, CLI errors,
output/settings protection, note numbering). CLI repros on
gg.vmd: --barefoot alone, fake/empty --model, flags without
input, --stats/--selftest extra args, existing output, and
model/settings overwrite with --force all exit 2 with the
files untouched; preset barefoot without model errors.
Headless gg plain/foot-lock 6,387 records, other capture
plain/foot-lock+barefoot 4,922, barefoot CLI on both models
prints the same sole numbers as above. Snapshot saved
(117 total).

## v1.69.3 — Core bug hunt: verdict sees planted soles
Confirmed-bug fix run (no new features), group 1 of 3: core
foot-lock/verdict/Auto. Repros were confirmed by hunt passes
against v1.69.2 before fixing.
- Verdict blind: it counted clamped IK offsets against
  -sole_y-0.02, which Auto floor/foot-lock makes structurally
  ~0, ignoring pitch. First capture Auto+foot-lock read green
  "No feet under floor" while 24.4% of planted soles were
  under. With a model loaded the verdict now uses the planted
  sole simulation (under%/hover% of planted frames, same
  <=10/<=25 percent severity bands), EN+JA.
- Hover verdict ignored Center lift/foot-lock: gg+R1N4 Center
  -1.19 foot-lock off stayed red "hover 0.9"; foot-lock on
  Center +5 stayed green while sole median was +4.80. The
  simulation accounts both (internal reach drop on top of user
  Center). Evidence: gg/R1N4 Center -1.19 off now simulates
  hover 0.2% (under 51.6% at foot lift 0, shown instead);
  Center +5 foot-lock on simulates hover 100%, median +4.79,
  red. No-model fallback also subtracts negative Center lift.
- NaN/inf/non-unit IK quaternions poisoned foot-lock/reach/
  Auto (Auto dialog suggested "nan", Apply applied nothing).
  Quaternions are normalized (non-finite/zero -> identity) in
  rotation, IK records, interpolation, and emitted records
  (only when badly non-unit, so clean files stay byte-stable);
  non-finite frames are skipped in pitch/reach/optimizer;
  NaN severity is 0, not serious-by-default; the Auto dialog
  filters non-finite suggestions.
- XZ foot-slide lock bridged 1-2 frame cuts and teleported the
  pre-cut planted run to the post-cut median. Runs are now
  segment-aware like the Y adjustment.
- Sparse IK keys: planted speed was 0 unless f-1 existed, so a
  fast sparse foot classified planted and was XZ-locked to its
  median (adjustments +-21). Speed now uses the nearest
  previous kept key over the frame gap, never across a cut.
- Smooth/despike + foot-lock double-corrected IK Y (correction
  from original Y added to processed Y; a despike dip frame
  ended +0.221 hovering). Foot-lock, reach, graph preview, and
  the sole simulation now all measure against the processed
  (smooth/despike/loop/stabilize) signal fix() emits.
- Auto center search capped at -3.1 (reach cap 2.5 + 0.6); a
  synthetic body 5 too high needs -5. Search now runs from the
  reach deficit to the slider minimum -5 (samples precomputed,
  so the wider search stays fast). Reach percentile uses proper
  interpolation (int(n*0.75) was the maximum for n <= 4).
- Dynamic ik_floor=min(floor,0) left a rest sole above the
  floor (sole_y > 0) hovering sole_y. The clamp now allows the
  negative planted offset -sole_y while still overriding a
  positive floor level.
- Small: Auto Center -0.0 -> 0.0; partial presets reset
  raise/floor/barefoot to neutral like every other setting;
  floor slider/settings range extended to -10 (default stays
  0) so a no-clamp floor for the first capture (IK min -7.53)
  is representable.
Evidence: py_compile + --selftest pass (new regressions: NaN
severity/quat, percentile, dynamic clamp, sparse speed, XZ cut
bridge, bad-quat foot-lock/reach/Auto, despike+foot-lock dip
plants at -0.04, sole_y 0.776 clamp, Auto -5 synthetic, verdict
accounting, -0.0). Headless both captures x both models x
barefoot on/off x plain/foot-lock, outputs re-parsed: gg 6,387
records/last 547, other 4,922/last 414 in every combination;
planted medians ~0.00 with foot-lock on gg for both models
shod and barefoot. Snapshot saved (116 total).

## v1.69.2 — Barefoot prompt: Don't show again + popup reset
Ryan addendum: the barefoot guidance needs a "Don't show again"
option, persisted, plus a Settings option to reset popup
preferences. What changed: enabling Barefoot now also opens a
guidance popup (same EN/JA wording as the header hint) with a
"Don't show again" checkbox; checking it persists
dismissed_popups.barefoot_guidance in settings. Settings gained
a "Reset popup preferences" button (EN/JA) that clears all
dismissed popups so they show again. Config sanitizer keeps only
true dismissed flags. Evidence: Xvfb sequence — prompt shows on
enable, dismiss with Don't-show-again persists to settings.json,
relaunch (Barefoot still on) toggling off/on shows no prompt,
Settings reset clears dismissal with confirmation, prompt
returns, OK without the checkbox shows it again next enable,
JA prompt/reset labels verified; --selftest dismissed-popup
sanitize cases; headless captures unchanged (gg 6,387, other
4,922).

## v1.69.1 — Barefoot guidance: height-correction double-apply warning
Ryan: "make sure that you are told when you enabke barefoot mode
that you sohuld only enable it if your model doesnt have barefoot
height correction buil in". What changed: turning Barefoot on now
shows an orange guidance line under the header (EN + JA), also in
the model-load dialog and CLI --barefoot output. Wording is
accurate to detection: with no morphs found it states Ryan's rule
(only enable Barefoot if the model does NOT already fix its own
barefoot height in MMD; if it has a built-in height-correction
morph and you use it, leave Barefoot OFF or the correction
applies twice); when morphs were counted it names them exactly
and says enable those in MMD with no extra height fix. Detection
now records barefoot_height_correction (companion morph or a
root/IK shift inside the shoes-off group, e.g. R1N4 Shoesoff).
Evidence: --selftest guidance cases (counted-with-height,
counted-no-height, estimated, JA); headless both captures plain
+ foot-lock unchanged (gg 6,387, other 4,922); CLI --barefoot
guidance printed for Honey Whip ('Boots off + Barefoot height')
and R1N4 ('Shoesoff'); Xvfb GUI: hint hidden initially, shown
with general rule on toggle, morph-specific text after loading
Honey Whip, JA after language toggle, hidden again when off.

## v1.69.0 — Barefoot toggle: sole measured with shoes off
Ryan: "what if i want teh mdoel to be barefoot, a lot of these
models, atleast teh r18 ones, have abarefoot option, that would
messup foot level". Right: shoe/boot sole and heel thickness is
baked into the rest-pose sole geometry, so foot-lock/Auto tuned
for shoes leaves bare feet hovering (or digging).
What changed: a "Barefoot" checkbox beside Easy mode in the
header, persisted in settings (and presets/settings notes) like
Easy mode. When on, read_pmx_foot applies the model's
shoes-off/barefoot morph at 1.0 before measuring the sole:
vertex offsets reshape the foot, material morphs hide the
shoe/boot meshes (those vertices are excluded), and a companion
height bone morph's root/IK-parent Y shift folds into the
effective sole height. The model label and load dialog say which
morph(s) were used and remind Ryan to enable them in MMD too.
Stockings/socks morphs never count as barefoot. If the model
has no shoes-off morph, a plain estimate raises the sole 0.30
(typical sole thickness) and the label says "barefoot
estimated". CLI gained --barefoot (with --model); presets and
settings notes carry barefoot + barefoot_morph, and loading a
note/preset re-measures the model. Japanese label included.
Morphs found in Ryan's models: R1N4 has group morph "Shoesoff"
(hides the Shoes material, position adjustment drops the root
0.35): sole 0.039 shod -> -0.311 barefoot. Honey Whip has group
"Boots off" (hides both boot materials, "_Barefoot V" vertex
morph reshapes the foot, sole 0.776) plus a separate "Barefoot
height" bone morph (center + IK parents -0.74): sole -0.151
shod -> 0.036 barefoot. Both detected automatically.
Evidence: py_compile + --selftest pass (new cases: morph picking
with a stockings decoy and separate height companion, synthetic
PMX shod sole 0.0 -> barefoot 0.05, no-morph estimate 0.30,
config/preset persistence); headless both captures plain +
foot-lock unchanged (gg 6,387/last 547, other 4,922/last 414,
outputs re-parsed); CLI --barefoot foot-lock on gg with both
models (6,387, morph note printed); planted-sole simulation on
gg keeps median ~0.00 shod and barefoot on both models, with
the reach body-drop adjusting (R1N4 0.889 -> 0.547, Honey Whip
0.657 -> 0.848); Xvfb GUI with isolated config: toggle updates
sole -0.151 -> 0.036 and the model label, persists across
relaunch with barefoot geometry restored, toggling off restores
shod geometry. Built on v1.68.0 (responsive layout, landed in
parallel; base verified byte-identical before rebasing).
Snapshot saved (111 total), installer kit updated to 1.69.0
(README EN/JA) and re-zipped. Not proven: Ryan's MMD playback
with the barefoot morphs enabled.

## v1.68.0 — Responsive layout: controls cap and center
Ryan sent a video of v1.67.1 maximized on Windows: the graph
stretched full-width (fine), but the control rows stretched with
it — labels far left, sliders centered in a huge column, value
boxes and Auto buttons far right, preset row sparse. Measured
before the fix at 1920 wide: label-to-slider gap 651px,
slider-to-entry gap 503px.
What changed: the controls column (sliders, cuts, presets,
Save/Batch), the header buttons, and the Easy-mode block now cap
at 1060px and center on wide windows; the graph still stretches
the full window width (it also gained the old scrollbar column,
so it is wider than before). Sliders stretch within the capped
column, labels right-align next to their slider, and each value
box + Auto button share a sub-frame so they stay together right
after the slider. Save and Batch are equal halves (Save was
809px vs Batch 219px at the cap, from spanning unequal grid
columns). "Strip single-keyframe bones" moved beside Auto (all):
alone in column 3 its long label forced that column wide and
pushed every Auto button away from its value box. Narrow windows
are unchanged in behavior: controls use the full width and
scroll as before.
Evidence: py_compile + --selftest pass (new cap/padding
assertions); Xvfb geometry checks at 700/900/1280/1920 wide —
controls 687/887 full-width narrow, 1060 centered at x=103
(1280) and x=423 (1920), graph 684/884/1264/1904 full-width,
label/slider/entry/Auto gaps 8px at every width, Save=Batch,
Easy frame 1060 centered with equal buttons at 1920 and
full-width at 700, Japanese UI fits (reqw 693), scrolling to
bottom/top preserves centering; screenshots inspected at
900/1280/1920. Headless captures unchanged (gg 6,387 records
plain + foot-lock, other 4,922). Snapshot saved, installer kit
updated to 1.68.0 and re-zipped.

## v1.67.1 — Factory defaults are zero
Ryan: "make teh default zerto on everyhtiong". Fresh launches
(and Reset settings) now start from no change: foot lift 0
(was 4.5, a leftover from his first capture), floor level 0
(was 0.3), smoothing 0, center lift 0, center stabilize 0,
loop fade 0, spike repair 0, all toggles off, Start frame 0,
End frame = file length on open. Speed stays 1 and thinning
stays 1: 1 is their neutral (original speed, keep every
frame), while 0 would be invalid, not neutral. CLI defaults
match (floor was 0.3 there too). Saved user settings and
presets still override factory defaults exactly as before;
only the factory values changed. Auto suggestions unchanged.
Evidence: py_compile + --selftest pass (new factory-default
assertions); Xvfb fresh-config launch verified every slider
at zero/neutral, and a seeded settings file (raise 2.5,
floor -0.5, smooth 3) still overrode them; headless captures
unchanged (gg 6,387 records plain + foot-lock, other 4,922).
Snapshot saved, installer kit updated to 1.67.1 and re-zipped.

## v1.67.0 — Auto optimizes planted soles; window opens sensibly
Ryan: "it got worse wehn used auto" (gg.vmd + Honey Whip, ankle
1.77), plus "alos the windwos opens in a wierd size" with the Auto
dialog half-clipped at the top-left. Diagnosis with numbers:
Auto (all) evaluated each heuristic against the stale pre-Auto
settings (foot lift 4.5, End 900), so Center lift was measured
with almost no planted frames and suggested 0, erasing his manual
-0.66; foot-lock's internal reach drop (0.657 Honey Whip / 0.889
R1N4) mostly compensated, so planted sole median was ~0.002 either
way, but the 75th-percentile reach heuristic left p90 sole at
0.106/0.109 and 10.5%/11.2% of planted frames hovering over 0.1
(manual and old Auto alike). Also motion_jitter() read records
starting at read_vmd's tail offset, measured the morph/camera
tail, and always returned 0, so Auto smoothing never looked at
the motion (real gg jitter: 0.0088 over 0-900, 0.0075 over the
proposed 0-548, so smoothing 1, not 2).
What changed: Auto (all) now computes suggestions in dependency
order from the values Auto itself proposes (End, foot lift, floor,
smoothing, thinning, spike repair, then Center lift; Start frame
still never touched, editable confirmation unchanged). Center
lift is chosen by optimizing the simulated planted-sole objective
(reach-limited ankle, pitch-rotated sole contact, thinning
interpolation, smoothing included; score = MAE + 0.35 RMS +
0.8 under-floor fraction + 0.35 hover fraction + crouch penalty
past the reach deficit), sweeping drops from the reach deficit to
0.60 past it. gg.vmd results: Honey Whip Center lift -0.96
(median -0.000, p90 0.013, MAE 0.014, under 2.1%, hover 2.4%,
score 0.085 vs manual 0.124 / old Auto 0.126); R1N4 -1.19
(median 0.001, p90 0.033, MAE 0.018, under 1.8%, hover 2.2%,
score 0.086 vs manual 0.130 / old Auto 0.129). Other capture
326-740 also improves on old Auto (Honey Whip -0.35, score 0.702
vs 0.717; R1N4 -0.55, 0.621 vs 0.716). Window: default size is a
centered fraction of the screen (1280x929 on 1920x1080, 984x660
on 1366x768, 922x640 on 1280x720) instead of fixed 920x900;
size and position are remembered across launches (debounced save
on change, position parsed from geometry() so the title-bar
offset cannot drift it) and clamped on-screen when restored;
Auto and Settings dialogs center on the main window clamped
on-screen, native file/preset dialogs are parented to it.
Evidence: --selftest (jitter regression, optimizer beats manual
0/-0.66 on synthetic high body, geometry/dialog clamp cases);
headless both captures x both models, plain + foot-lock re-parsed
with exact last frames, optimized outputs written and re-parsed;
Xvfb GUI at 1920x1080 / 1366x768 / 1280x720: window on-screen,
Auto (all) from stale lift 4.5/End 900 suggests End 548, lift 1.3,
floor 0.2, Center lift -0.96, smoothing 1, thin 3, Start
untouched; Auto/Settings dialogs centered and clamped; moved
1000x700+60+50 geometry saved and reused on relaunch (clamped
for the taskbar on shorter screens). Installer kit updated to
1.67.0 and re-zipped. Not proven: Ryan's Windows launch/playback.

## v1.66.0 — default output name carries the loaded model
Ryan: "make it so it adds the model name after fixed when
genreating new title, because i made the animation for r1n, but
it works for honey whip creme". Default output is now
<name>_fixed_<Model>.vmd when a model is loaded (gg.vmd +
Miku_Honey_Whip_Crime_v1.21.pmx -> gg_fixed_Miku_Honey_Whip_Crime.vmd),
plain <name>_fixed.vmd with no model. Model tag is sanitized:
spaces to underscores, Windows-illegal characters dropped,
trailing version/_EN suffixes trimmed, capped at 48 chars.
Applied to the Save dialog default, append default, batch
outputs, and CLI default output (--model, else --model-name);
settings notes pair automatically
(gg_fixed_Miku_Honey_Whip_Crime_settings.txt). Evidence:
--selftest sanitizer/naming cases; headless both captures plain
+ foot-lock unchanged (gg 6,387/last 547, other 4,922/last
414); batch and CLI runs produced the model-tagged names (CLI
numbered "(2)" when the batch output already existed, originals
untouched); Xvfb GUI Save dialog initialfile verified
gg_fixed.vmd without a model and
gg_fixed_Miku_Honey_Whip_Crime.vmd with Honey Whip loaded.

## v1.65.0 — verdict severity levels (percent of kept frames)
Ryan: "35 isnt bad is it, add difrretn levels of severity, like i
dont think it sohguld be red text for 35 framers, thats barely
anytthing" — then specified severity is a PERCENT of total kept
frames, shown in the message. Before: any under-floor count at
all rendered red, any broken-data count amber, hover always
amber. Now count-based warnings (feet under floor, broken
NaN/infinity foot data, frozen-removed status) scale by percent
of kept frames: <=10% trivial (green, "Only 35 foot frames dip
under the floor (6%) - barely anything"), <=25% minor (amber,
"Some foot frames..."), >25% serious (red, "Many foot
frames..."). Percent is printed in every message, EN and JA.
Hover scales by distance: <=0.15 none, <=0.35 trivial green
("sits slightly high"), <=0.8 minor amber, >0.8 serious red.
The most severe warning wins the verdict line (a trivial
broken-data note no longer hides a serious under-floor count).
Evidence: --selftest severity cases (35/548=6% trivial,
35/60=58% serious, 10% boundary); Xvfb GUI synthetic series at
35/100/300 of 548 and 35 of 60 verified wording + colors in
both verdict labels, frozen status 100% red, real gg+R1N4
hover 0.9 red with foot-lock off and green "No feet under the
floor" with it on; headless both captures plain + foot-lock
unchanged (gg 6,387/last 547, other 4,922/last 414).

## v1.64.0 — foot-lock plants the sole, not the ankle (reach + pitch)
Diagnosis (Ryan's video: sandals hovering with a shadow gap
mid-motion): the clamp/foot-lock algorithm targeted ankle height
and ignored three things. (1) Leg reach: gg.vmd's hip sits at
about 11.0 (center offset +0.69 from Kinect retargeting onto a
shorter model) while R1N4's leg reach is 9.32 (thigh 4.37 + shin
4.94); the planted IK target is a median 0.83/0.66 units beyond
reach, 97-99% of planted frames, so the ankle physically cannot
reach the target and the sole hovered a median 0.82/0.68 units
with foot-lock on — barely better than plain (0.81/0.65). No IK
setting can fix that; the body has to come down. (2) Foot pitch:
ankle/toe bones carry only frame-0 keys, pitch comes from the
leg-IK rotation (gg median -3.3/-1.0 degrees toe-down, other
capture -8.7 left); the old ankle-offset-0 target let toe-down
feet dig (other capture planted sole median -0.15 left). (3) Sole
geometry: R1N4's sole rests at y=0.039, heel 0.33 behind the
ankle, toe 1.89 ahead; Auto floor (-ankle+0.05 = -0.95) let the
sole sink nearly a full unit under the floor.
What changed: read_pmx_foot() parses sole height and heel/toe
extents from the model vertices, leg reach, IK rest positions,
and the root-to-hip bone chain. Foot-lock now eases a planted
foot so the pitch-rotated sole contact point sits on the floor;
strong toe-down is treated as toe-off (toe touches, heel stays
up, not flattened) and strong toe-up as heel strike. When
foot-lock is on and most planted frames cannot reach, the whole
body drops by the 75th-percentile reach deficit (gg: 0.89; other
capture: 0, its median deficit is negative), less any negative
Center lift already set. Auto center lift suggests that drop
(-0.89 for gg) and Auto floor is sole-based (0.01 for R1N4).
The verdict line warns when the body sits too high for the legs
to reach and foot-lock is off. Contact smoothing is now
center-weighted (flat averaging diluted corrections at contact
edges). Standing rules intact: Auto never touches Start, editable
confirmation, arrow keys, Japanese bone names untouched,
originals never overwritten by default.
Evidence: planted sole height simulated the MMD way (ankle
reach-limited from the FK hip, sole points rotated by IK pitch).
gg foot-lock: median 0.82/0.68 -> 0.001/-0.002, p10 -0.014/-0.015.
Other capture foot-lock: median -0.15/0.03 -> -0.016/0.032 (p10
still about -0.3 on single-frame hop transients, left alone to
avoid pops). Plain saves unchanged (gg 6,387 records last 547;
other 4,922 last 414). py_compile + --selftest pass, with new
selftest cases for pitch contact and reach drop. Xvfb GUI smoke:
model + gg loaded, Auto floor 0.01, Auto center -0.89, hover
verdict without foot-lock, save 6,387 records. Not proven:
Ryan's MMD playback of the new output, Windows installer build.

## v1.63.0 — renamed to Kinect VMD Polish
What changed: Ryan renamed the program so the name says what it is
for — polishing VMD motions made by Kinect capture. Display name is
now "Kinect VMD Polish" everywhere: window title, dialog titles,
Help > About (English and Japanese: "Kinect VMD Polish について"),
graph/preset default filenames, settings-note header, CLI
--version/description, README/README-JA, Bowlroll description, and
the installer kit (app name, Kinect VMD Polish.exe, Start Menu and
desktop shortcuts, Kinect-VMD-Polish-Setup-x.y.z.exe, build.bat and
the GitHub workflow). The installer AppId GUID is unchanged, so it
upgrades an existing VMD Fixer install in place. The script filename
(fix-vmd-gui.py) and versions/ snapshot naming are unchanged for
continuity. About text now says "Kinect-captured" in both languages.
Settings folder renamed with migration: Windows
%APPDATA%\Kinect VMD Polish\settings.json, Linux
~/.config/kinect-vmd-polish/settings.json. On first run the newest
previous settings file is copied over — %APPDATA%\VMD Fixer\
settings.json (or ~/.config/vmd-fixer/settings.json) first, else
~/.fix-vmd.json — and old files are left in place as backups, never
deleted. If the new location cannot be written, the newest previous
file is read for that run. Preset export now refuses the current
settings file and both previous locations. The built-in --selftest
migration case now covers rename migration (VMD Fixer file wins over
~/.fix-vmd.json, legacy-only fallback, corrupt new file -> .bak).
Evidence: py_compile clean; --version prints "Kinect VMD Polish
1.63.0"; --selftest passed. Headless both captures, plain and
dynamic foot-lock: gg 0-547 lift 1.2 floor -0.95 -> 6,387 records,
last frame 547 (foot-lock IK medians 0.000/0.001); other capture
326-740 lift 4.5 floor 0.3 -> 4,922 records, last frame 414
(foot-lock IK medians 0.0/0.0); outputs re-parsed. Xvfb GUI with
isolated HOME/XDG seeded at the previous vmd-fixer settings path
(easy_mode true + preset) plus a conflicting ~/.fix-vmd.json:
title "Kinect VMD Polish v1.63.0", Easy mode active from the
migrated settings, new kinect-vmd-polish/settings.json created,
previous files kept, Help menu shows "About Kinect VMD Polish"
(and "Kinect VMD Polish について" with lang=ja), second launch
reads the new file. Not proven: real Windows launch/installer
build (path logic unit-tested via the Linux/XDG equivalent).

## v1.62.0 — settings move to AppData / XDG config, with migration
What changed: settings (defaults, window size, guide, presets, Easy
mode, recents, language) no longer live in ~/.fix-vmd.json. They now
live where each OS expects app data: %APPDATA%\VMD Fixer\settings.json
on Windows, $XDG_CONFIG_HOME/vmd-fixer/settings.json (default
~/.config/vmd-fixer/settings.json) on Linux. Each user's own account
folder is used automatically. Migration: on first run, if the new
file is missing and ~/.fix-vmd.json exists, it is copied to the new
location; the old file is left in place as a backup, never deleted.
If the new location cannot be written, the old file is read for that
run so settings are not lost. All reads/writes use the new path,
including the Settings dialog label and the preset-export guard
(which now refuses both the new and legacy settings files). A
corrupt new file is moved to settings.json.bak and defaults load,
same as before. The built-in --selftest now covers migration.
Evidence: py_compile and --selftest pass. Headless both captures,
plain and dynamic foot-lock: gg.vmd frames 0-547, lift 1.2, floor
-0.95 -> 6,387 bone frames, last frame 547, IK median -0.143 plain /
0.0 foot-lock; justwokrplsidecanymore.vmd frames 326-740, lift 4.5,
floor 0.3 -> 4,922 bone frames, last frame 414, IK median 0.3 plain /
0.0 foot-lock. Path logic unit-checked: Windows APPDATA and XDG
(absolute honored, relative ignored per spec). Xvfb GUI test with an
isolated HOME/XDG: seeded legacy ~/.fix-vmd.json with easy_mode true
and a preset; first launch created the new settings.json with both,
Easy mode active, legacy file kept; second launch read the new file
and ignored the stale legacy; corrupting the new file loaded
defaults with a .bak kept and no crash.

## v1.61.0 — Easy mode, persistent across instances
What was added: an Easy mode for beginners. The Easy mode checkbox at
the top of the window (also Options menu and Settings dialog) hides the
advanced sliders, cut section, presets, and menu bar, leaving three
steps: Open motion, Auto (all) with the usual editable confirmation,
and Save cleaned motion, plus the graph, verdict, and output estimate.
Show advanced controls (or unchecking Easy mode) brings everything
back with settings untouched — hiding never resets values. The choice
is saved immediately to ~/.fix-vmd.json ("easy_mode") when toggled and
again on close, so the next launch opens in the same mode even if the
window was killed instead of closed cleanly. Japanese labels included.
Standing rules unchanged: Auto never touches Start frame, Auto values
need the editable confirmation, arrow keys still work in advanced
mode, Japanese bone names untouched, originals never overwritten by
default.
Evidence: py_compile and --selftest pass. Headless CLI on both
captures, plain and dynamic foot-lock: gg.vmd frames 0-547, lift 1.2,
floor -0.95 -> 6,387 bone frames, re-parsed last frame 547;
justwokrplsidecanymore.vmd frames 326-740, lift 4.5, floor 0.3 ->
4,922 bone frames, re-parsed last frame 414. Xvfb GUI script with an
isolated config: default launch is advanced; toggling Easy mode hides
the scrollable controls/scrollbar and menus and shows the Easy panel;
config file contains easy_mode true immediately; verdict/status mirror
into the Easy panel; Auto (all) opens the editable confirmation and
leaves Start unchanged; destroying the window without on_close and
relaunching reopens in Easy mode; Show advanced controls restores the
controls and persists easy_mode false; third launch stays advanced;
Japanese toggle label reads 簡単モード. Config sanitizer: non-boolean
easy_mode values fall back to false.

## v1.60.28 — bug hunt: Settings dialog had no Cancel
What was broken: the Settings dialog could only be dismissed by the
window close button. Fix: Cancel button (Japanese label included).
Evidence: menu Xvfb script and harness pass.

## v1.60.27 — bug hunt: small-screen fit, modal shortcuts, mirror light, CLI preset keys
From the final probe. What was broken: the default window opened
taller than a 1366x768 screen so Save was unreachable without
resizing, and saved sizes were not clamped to the screen; keyboard
focus did not scroll controls into view; the cut row squeezed at
narrow widths; global shortcuts and mouse wheel acted behind modal
dialogs, and Ctrl+Z in a text entry undid cuts; mirroring left
light records unmirrored and preserved a corrupt tail verbatim;
CLI presets ignored smart_thin/strip_single (and there was no
--strip-single flag, and --preset "" was silently ignored); loop
fade at/above the kept-frame count silently did nothing; sparse
center keys never counted as frozen; batch ignored
rename-to-model and notes omitted smart_thin/model/ankle; Auto
dialog labels and the cut list stayed English in Japanese mode;
preset import overwrote same-named presets silently, export could
replace the settings file, and saving config detached a symlinked
config. Fix: window clamped to screen, focus scrolls into view,
minimum width 900 and cut total moved out of the cut row, modal/
entry-aware shortcuts, light x negates and corrupt tail + mirror
refuses, CLI preset keys wired with --strip-single, loop fade
clamps, frozen needs 3+ held center keys (sparse allowed), batch/
note completeness, Japanese refresh, import/export/config guards.
Evidence: 1366x768 Xvfb window fits with Save reachable after
scroll; harness, --selftest, GUI and menu Xvfb scripts pass.

## v1.60.26 — bug hunt: tail remap was quadratic under thinning
What was broken: with thinning on, each morph/camera record scanned
every emitted frame to find the nearest kept one (20k morphs took
seconds). Fix: bisect over the sorted emitted frames. Evidence:
both-captures harness passes with identical outputs.

## v1.60.25 — bug hunt: header check accepted garbage versions
What was broken: any file starting "Vocaloid Motion Data" plus
garbage was accepted as a motion. Fix: require the standard
"Vocaloid Motion Data 0002" header this parser's layout assumes.
Evidence: both captures still parse in the harness; --selftest
passes.

## v1.60.24 — bug hunt: batch start past end reported fake success
What was broken: batch-cleaning a file shorter than the Start frame
clamped both to its last frame and reported success with a 1-frame
output. Fix: that file now reports a plain per-file error ("start
frame N is past this file's end") and the rest of the batch
continues. Evidence: both-captures harness passes.

## v1.60.23 — bug hunt: probe leftovers (extremes, sparse frozen, camera mirror)
From the engine and fresh-eyes probes. What was broken: extreme but
finite CLI/preset values (--foot-lift 1e308, --speed 1e-308) crashed
with an OverflowError traceback packing float32; Remove frozen
treated the whole unkeyed span between two sparse center keys as
frozen and could delete sections of hand-keyed motions; carried
bones used the last record in file order instead of the latest
frame; mirroring left camera records unmirrored; smart-thin and
strip-single were silently dropped from presets and smart-thin from
settings notes; a newline in a settings-note value could inject
extra keys; three Auto-dialog labels stayed English in Japanese
mode; a failed model load left inconsistent model state. Fix:
range bounds with plain errors, frozen runs require consecutive
center keys, carry picks latest frame, camera x/rotation negate on
mirror, preset/note keys completed, note values newline-stripped,
Japanese labels added, failed model load clears state and the
remembered model. Evidence: CLI extremes now rc=2 plain errors;
harness, --selftest, and GUI Xvfb script pass.

## v1.60.22 — bug hunt: window did not fit smaller screens
Found by the fresh-eyes probe of v1.60.20. What was broken: the
920x1080 default (and 780x920 minimum) does not fit a 1366x768
laptop screen, so Save sat off-screen there. Fix: controls now live
in a scrollable area under the graph (mouse wheel scrolls them, the
graph keeps its own wheel zoom), default window 920x900, minimum
780x640. Evidence: at 920x700 under Xvfb the graph is 769x286, the
controls area scrolls, and Save is reachable and mapped inside the
window after scrolling to the bottom; GUI, menu, and harness tests
pass.

## v1.60.21 — bug hunt: batch settings note recorded the wrong End
What was broken: after the batch full-length fix, batch settings
notes still recorded the loaded file's End frame even though each
file was cleaned to its own end, so loading the note later would
reproduce different settings. Fix: the note records end: full in
that case (note loading ignores a non-numeric end). Evidence:
both-captures harness passes.

## v1.60.20 — bug hunt: verdict hid broken foot data
What was broken: a motion with NaN/inf foot IK heights showed the
green "No feet under the floor" verdict, because non-finite points
were skipped in the clip count. Fix: the verdict now reports broken
foot frames (and that saving repairs them) in English and Japanese.
Evidence: GUI Xvfb script and both-captures harness pass.

## v1.60.19 — bug hunt: Japanese stats/about/shortcuts dialogs
What was broken: Motion stats, About, and Keyboard shortcuts dialogs
stayed English in Japanese mode, and the shortcuts text did not
mention Ctrl+Shift+Z redo. Fix: Japanese forms of all three dialogs;
shortcuts list updated in both languages. Evidence: menu-invocation
Xvfb pass and both-captures harness pass.

## v1.60.18 — bug hunt: window too small, batch truncation, false graph-save success
Found by the independent GUI probe. What was broken: the default
640x640 window was far smaller than the layout needs (~877x1021
requested), so on first launch the graph was squeezed to 1x1 and
Save/Batch/status/Spike-repair were off-window. Batch clean used the
loaded file's End frame for every file, silently truncating longer
motions (977-frame file came out 901 frames). Save graph image
ignored canvas.postscript's error-string return and reported
"Graph saved" when nothing was written. Cutting every frame saved
an empty motion with no warning. Ctrl+Shift+Z did not redo.
Settings defaults outside slider range (999, inf) persisted
verbatim. Half-typed slider text stayed displayed after focus left.
Fix: default window 920x1080, minimum 780x920, config size/raise/
floor clamped to sane ranges; batch End at the loaded file's end now
means each file's full length; graph save checks the result; empty
output asks first; Ctrl+Shift+Z and Caps variants redo; settings
clamp; entry focus-out restores the real value; reset restores
config smoothing. Evidence: Xvfb geometry shows 920x1080 window,
669x321 canvas, Save mapped at y=984; batch of the 977-frame capture
now writes all 11,104 bone frames ending at 976; GUI script,
harness, and --selftest pass.

## v1.60.17 — bug hunt: config save temp collision
What was broken: save_config wrote through one fixed temp name
(.fix-vmd.json.tmp), so two VMD Fixer windows saving settings at the
same moment could interleave and replace the config with a torn
file. Fix: unique temp file via mkstemp, cleaned up on failure, same
as motion saves. Evidence: menu-invocation Xvfb pass (which saves
config repeatedly) and both-captures harness pass; PMX mutation fuzz
(200 trials) and settings-note fuzz (100 malformed notes through the
GUI) produced no non-plain errors.

## v1.60.16 — bug hunt: save errors named the temp file
What was broken: saving to an unwritable folder reported the atomic
temp file's random name ("[Errno 2] No such file or directory:
'/proc/nope/.o5.vmd.8j9_bou8.tmp'") instead of the destination the
user chose. Fix: atomic-save failures are re-raised naming the
destination path with the OS reason. Evidence: CLI save to
/proc/nope now reads "cannot write to /proc/nope/o.vmd: No such file
or directory"; full CLI flag matrix (all cleanup flags together,
foot-lock with model, stats, version, unknown preset, missing input,
overwrite refusal, --force) behaves plainly; harness and --selftest
pass.

## v1.60.15 — bug hunt: stale model state, unbounded undo stack
What was broken: opening a PMX with no ankle bones set ankle height
to None but left the previous model's name in the label and dynamic
foot-lock switched on, so the window claimed a model was loaded when
none was; Rename-motion-to-model used the remembered model filename
even when no model was loaded in this session; the cut undo stack
grew without bound. Fix: failed model load clears the label and
foot-lock; rename only applies with a model actually loaded; undo
history is capped at 100 snapshots through one helper used by every
cut-changing action. Evidence: GUI Xvfb script passes (including
reset/undo); both-captures harness unchanged.

## v1.60.14 — bug hunt: graph preview ignored cuts
What was broken: the preview and Save disagreed about cut/frozen
sections. The under-floor verdict counted foot frames inside cut
sections the user was already removing; contact markers drew across
cuts; the foot-lock preview computed adjustments over the full range
including cut frames (and its cache key did not include the cut
list, so adding a cut reused stale adjustments); the status estimate
double-subtracted frames that were both cut and frozen. Fix: draw()
builds one removed-frame set (cuts + frozen) and the verdict,
contact spans, foot-lock kept list, cache key, and status count all
use it. Evidence: GUI Xvfb script passes; both-captures harness and
--selftest unchanged.

## v1.60.13 — bug hunt: regression cases locked into --selftest
What was missing: the built-in self-test covered the happy paths, so
every bug found in this hunt could regress silently. Fix: --selftest
now also asserts plain ValueErrors for smooth=-1, NaN foot lift,
speed 0, a 10,000,000-frame range, and negative cuts; morph-only
motions report and keep their tail; thinning keeps a lone hair
bone; NaN input data saves with only finite values; appending after
an empty file ends at the right frame; corrupt config shapes
sanitize to defaults. Evidence: --selftest passes; 200 randomized
property trials (random sparse motions x random setting combinations)
re-parse with no duplicate bone+frame records, no non-finite values,
no zero quaternions, and tail frames inside the output range;
both-captures harness unchanged.

## v1.60.12 — bug hunt: out-of-range cuts and frame ranges in the GUI
What was broken: Add cut accepted negative or past-the-end frame
numbers (cut total and graph shading then lied, even though fix()
clamped internally); Save accepted Start below 0 or End past the
last frame, producing a status estimate for frames that do not
exist; Batch had no range check at all; Auto end could suggest an
end before the current Start, which Save then rejected; a settings
note could leave End before Start. Fix: cuts outside 0..last are
refused with a plain warning and partial overlaps are clamped;
Save/Batch validate the range up front; Auto end never goes before
Start; note loading repairs End < Start. Evidence: GUI Xvfb script
still passes end to end; both-captures harness unchanged.

## v1.60.11 — bug hunt: mirror left morph/IK names unswapped
What was broken: Mirror left-right swapped bone names but not the
tail sections. Repro: a motion with a left-wink morph (ウィンク左)
and a left-leg IK display record came out mirrored in the bones but
still winking with the left eye and toggling the left IK. Carried-in
bones also bypassed the output sanitizer and linear-interpolation
rewrite applied to every other record. Fix: tail remapping takes the
mirror flag and swaps left/right in morph names and IK display
entry names; carried records get the same non-finite/zero-quaternion
sanitize and linear-interp treatment as emitted records. Evidence:
the repro file now outputs ウィンク右 and 右足ＩＫ; both-captures
harness and --selftest pass (double-mirror identity in selftest
still holds).

## v1.60.10 — bug hunt: smoothing blended across cuts
What was broken: smoothing windows followed kept-record order, so
frames either side of a cut blended into each other despite the
code comment claiming otherwise. Repro: pose y=0, cut 30 frames,
pose y=10, smoothing 2 — the seam frames came out 1.11/3.33/6.67/
8.89, a morph between two poses that were never adjacent. Despike
and center-stabilize windows had the same record-count logic, and
foot-lock smoothing averaged in zeros for cut frames, diluting the
correction at every cut edge. Sparse hand-keyed motion also blended
records far apart in time because the window counted records, not
frames. Fix: kept frames are split into contiguous segments;
smoothing/despike/stabilize/foot-lock windows stay inside one
segment and inside their frame radius. Evidence: the seam test now
stays 0,0,0,0,10,10,10,10 with smoothing on; both-captures harness
records/last frames unchanged; --selftest passes.

## v1.60.9 — bug hunt: Japanese UI left half the window in English
What was broken: the Japanese toggle translated only widget labels
present in the JA table. The Spike repair slider and Strip
single-keyframe bones checkbox had no entries; everything drawn on
the graph (guide text, Center height, Left/Right foot, Floor, cut
markers, Auto end marker, frame axis), the status line, the
under-floor verdict, and the cut list stayed English; Settings and
Auto dialogs created after toggling also opened in English. Fix:
added the missing table entries, graph/dialog/status/verdict/cut
text now goes through a _t() lookup at draw/creation time, and the
status/verdict/axis/cut strings have Japanese forms. Evidence: Xvfb
walk of every widget and canvas text after toggling to Japanese
shows no remaining English UI strings (file paths aside), toggling
back restores English; GUI test script and both-captures harness
pass.

## v1.60.8 — bug hunt: NaN/inf motion data, append shift
What was broken: non-finite values inside a motion file poisoned
everything they touched. Repro: one NaN center height made frozen
detection flag the entire motion (every comparison with NaN is
false, so the "still" run never broke) and Remove frozen sections
deleted all of it; smoothing spread one NaN/inf sample across its
whole window (2 non-finite values became 10); plain saves wrote
NaN/inf positions and zero quaternions straight through, which MMD
renders as vanished/exploded bones; stats/jitter/Auto included
non-finite samples. Append also shifted by last-bone-frame + 1, so
appending after an empty file left a phantom frame-0 gap and after
a morph-only file overlapped its morph timeline. Fix: frozen runs
break on non-finite heights; smoothing/despike ignore non-finite
samples (despike treats a non-finite frame as a spike and repairs
it from the median); output records are sanitized (non-finite
position components become 0, non-finite or zero quaternions become
identity); stats, jitter, and Auto suggestions use finite samples
only; append shift is tail-aware and zero for an empty base.
Evidence: NaN/inf synthetic motion now saves with 0 non-finite
values and 0 zero quaternions under plain/smooth/despike/dynamic;
moving center with one NaN frame keeps all 61 frames with frozen
removal on; append empty+base ends at frame 60, morph-only+base at
561; 300 seeded fuzz mutations of gg.vmd through read/stats/jitter/
fix produced only plain errors; all-features combo (cuts, thinning,
smoothing, despike, mirror, speed 0.25/2, foot-lock, stabilize, loop
fade, linear interp, smart thin) re-parses on both captures with no
duplicate bone+frame records and morphs preserved; harness and
--selftest pass.

## v1.60.7 — bug hunt: overwrite bypasses, CLI preset precedence, atomic save
What was broken: overwrite-original protection compared absolute
paths only. Repro: saving onto a symlink (or hardlink, or a
differently-cased path on Windows) pointing at the input skipped the
confirmation and the CLI --force check. Atomic save used one fixed
temp name beside the destination, so two simultaneous saves to the
same output could clobber each other's temp file, and saving onto a
symlink replaced the link itself, detaching it from its target.
CLI --preset silently overrode explicit flags: `--preset p
--foot-lift 0` still applied the preset's lift. Fix: a same_path
helper (samefile when both exist, normcase abspath otherwise) guards
GUI save, append, and CLI output; atomic save writes through
symlinks to the real file and uses a unique temp file; CLI numeric
options default to None so presets fill only unset settings and
explicit flags win. Evidence: CLI output onto a symlink to the input
now refuses without --force; preset raise 5.0 with explicit
--foot-lift 0 --floor 0.3 produces IK offset 0.3 (explicit values),
not 3.0; both-captures harness and --selftest pass.

## v1.60.6 — bug hunt: GUI entry crash, plain dialog errors, preset/note guards
What was broken, found by driving the GUI under Xvfb: clearing a
slider value box to type a new number raised TclError ("can't assign
non-numeric value to scale variable") because the entry and scale
shared one numeric variable — the same applied to the Settings
dialog. Save/append/stats/export-presets/save-graph failures printed
tracebacks instead of messages. A preset or settings note could turn
dynamic foot-lock on with no model loaded, silently assuming ankle
height 1.0 (the guard added in v1.50.0 only covered the checkbox).
A malformed settings note (cuts as ['ab', [10, 20]], speed: nan,
thin: 0) crashed or applied nonsense. Saving/duplicating a preset
over an existing name, and renaming onto one, silently destroyed it.
Reset left smart-thinning, contact markers, write-note, guide, the
preset picker, cut boxes, and graph view untouched. Thin/center-lift
were saved on close but never restored. The Auto dialog accepted
"nan" as a value. Fix: slider entries use a synced text variable
(half-typed text leaves the slider alone, valid numbers clamp and
apply); Settings entries likewise; all dialog actions report plain
errors; preset/note/batch/save enforce the foot-lock model guard;
note values are type/range validated with cuts checked pair by pair;
preset overwrite/rename collisions ask or refuse; reset is complete;
thin/center-lift restore on startup; Auto rejects non-finite values;
graph drawing skips non-finite curve points. Evidence: Xvfb script
loads gg.vmd, types "-" into three value boxes, applies a foot-lock
preset with no model (left off, warned), loads the malformed note
(only the valid cut applies), resets and undoes, saves to an
unwritable path (plain error) and a good path, rejects Auto "nan",
toggles Japanese twice, loads zero-frame and morph-only files;
both-captures harness and --selftest pass.

## v1.60.5 — bug hunt: corrupt config and preset values
What was broken: the settings file was trusted as-is. Repro: a
config with presets as a list crashed `save_preset` with TypeError;
recent as a dict or width as a string would crash the menus/startup;
a top-level JSON list was merged into defaults; imported presets
carried unchecked values (raise "high", speed -1, thin 0, mirror
"yes") straight into the sliders; a preset literally named "(none)"
shadowed the empty choice; renaming a preset onto an existing name
silently destroyed the other preset. Defaults were also shallow-
copied, so mutating a loaded config's presets/recent lists could
mutate the shared DEFAULTS. Fix: loaded config is sanitized to safe
types and ranges (finite numbers, whole-number smooth/thin/size,
string paths, en/ja language, string-only recent lists, presets
cleaned key by key); non-dict or unparseable config is moved to
.fix-vmd.json.bak as before; preset save/import share the same
cleaning and skip empty/"(none)" names; rename refuses to overwrite
an existing preset. Evidence: list config, wrong-type config,
bad-value presets, and junk config each load to safe defaults (junk
and list preserved as .bak); a good config round-trips unchanged;
rename-onto-existing returns False with both presets intact;
both-captures harness and --selftest pass.

## v1.60.4 — bug hunt: corrupt PMX models, split multibyte names
What was broken: `read_pmx_ankle` trusted every length and count in
the file. Repro: a 5-byte "PMX " file raised IndexError, a 17-byte
header raised struct.error, junk after the magic tried to unpack at
offset 269,422,114, and the CLI printed a traceback for `--model`
pointing at any of these. A NaN ankle height in a model would flow
into Auto floor and foot-lock. Separately, `--model-name` with ten
Japanese characters sliced the Shift_JIS bytes at 19, splitting the
tenth character and writing a corrupt half-character into the motion
header; mirrored bone names had the same byte-slice truncation. Fix:
the PMX parser bounds-checks the header settings, every text length,
record count, and skip, and raises one plain "that PMX model file
looks truncated or corrupt" ValueError (non-PMX files and models
without ankle bones still return None); non-finite ankle heights are
rejected; model-name and mirrored-name truncation now stop at whole
characters. Evidence: R1N4 model still reads ankle 1.005; truncating
it at 4/10/17/50/100/1000/10000/100000/half length each gives the
plain error; CLI `--model` on junk exits with the one-line message;
ten-character Japanese model name writes nine whole characters plus
padding; both-captures harness and --selftest pass.

## v1.60.3 — bug hunt: thinning/cuts deleting bones, duplicate records
What was broken: bones could silently vanish from the output.
Repro: a bone keyed only on a frame that thinning dropped (hair
bone at frame 1, thin=3) was deleted outright; a bone keyed only
inside a cut section was likewise lost, even though trimming the
start has carried such bones in since v1.8.3. Strip-single counted
keyframes in the whole input file, so a bone keyed twice outside the
kept range and once inside survived stripping, and vice versa.
Duplicate bone+frame records passed through except at speed > 1,
where the first was kept — the opposite of how MMD resolves them.
Fix: thinning keeps the first frame of any bone that would otherwise
have no emitted keyframe; the carry-in rule now covers bones keyed
only in cut/frozen/thinned sections (last keyframe at or before End
carried to frame 0); strip-single counts keyframes in the output;
duplicate bone+frame records are always deduplicated keeping the
last. Evidence: thin=3 output now contains the hair bone, cut-only
bone is carried in, thin+strip removes it again as intended;
both-captures harness unchanged (6387/4922 records, last 547/414 —
neither capture has duplicate bone+frame records); --selftest passes.

## v1.60.2 — bug hunt: morph/camera-only files, tail collisions, append overflow
What was broken: `read_vmd` computed the last frame from bone records
only. Repro: a morph-only motion (morph key at frame 500, no bones)
reported last frame 0, stats claimed 1 frame, and saving it trimmed
the whole morph tail away (97-byte file became 74 bytes); same for
camera-only files. Two morph keys before the Start frame both moved
to frame 0, leaving duplicate morph+frame records. A tail section
that did not parse was copied through unshifted when trimming, so
morph/camera frames silently pointed at the wrong moments.
Appending a motion whose frames sit near the 32-bit limit crashed
with a struct error, and an unparseable tail in either append input
was silently dropped. `motion_jitter` skipped header validation: a
junk file made it loop over a garbage record count (hang) or crash
with a struct error. Fix: last frame now includes morph/camera/
light/shadow/IK tail frames; stats report 0 frames for a truly empty
motion; tail remapping keeps only the last record when shifted
records collide on the same name+frame; `fix()` refuses with a plain
message when an unparseable tail would need shifting (neutral saves
still preserve it byte-for-byte); append checks frame overflow and
tail parseability up front with plain errors; `motion_jitter`
validates through `read_vmd`. Evidence: morph-only file now reports
last frame 500 and round-trips at 97 bytes; zero-frame stats show
0 frames; trimming the unparseable-tail file exits with the plain
message; both-captures harness exact (547/414, plain and foot-lock);
--selftest passes.

## v1.60.1 — bug hunt: invalid settings validated, plain CLI errors
Bug hunt pass 1 (no new features). What was broken: `fix()` accepted
any numbers. Repro: `--smooth -1` crashed with ZeroDivisionError;
`--foot-lift nan` silently wrote NaN foot heights into the output;
`--speed inf` collapsed the motion to a single frame, `--speed 0`
and `--speed nan` were silently treated as 1x; `--despike -1`
median-filtered every frame; `--stabilize 5` overshot wildly; an end
frame of 10,000,000 hung for over 50 seconds building the kept-frame
list; reversed cuts passed directly to `fix()`/`merge_cuts()` were
kept reversed; CLI failures printed Python tracebacks. Fix: `fix()`
validates every setting up front (whole-number frames/smoothing/
thinning/loop-fade, finite lift/floor/center/speed/stabilize/
despike/ankle, speed above 0, stabilize 0–1, smoothing 0–30,
thinning 1–1000, frame range capped at 2,000,000, cut pairs
normalized) and raises plain ValueErrors; output frame overflow past
the VMD 32-bit limit is rejected; `parse_cuts` reports bad sections
plainly; the CLI catches fix/model errors and exits with a one-line
message instead of a traceback; `contact_spans` iterates recorded
frames instead of the whole range so a huge sparse range cannot hang
the graph. Evidence: each repro above now exits with a plain
one-line error; standard harness on both captures (gg 0–547 lift
1.2 floor −0.95, other 326–740 lift 4.5 floor 0.3, each plain and
foot-lock) re-parses with exact last frames 547/414; --selftest
passes.

## v1.60.0 — cached foot-lock graph preview
The graph caches dynamic foot-lock adjustments keyed by file, modification time, range, lift, and ankle height, instead of re-reading and recomputing on every redraw (hover, zoom, slider drags). Xvfb test confirms the cache fills and redraws reuse it. Headless harness and self-test pass.

## v1.59.0 — remember output folder
The save dialog opens in the last output folder used, instead of always beside the source motion. Full Xvfb GUI smoke test (open, cut, undo, preset, model, save, zoom/pan/hover), headless harness, and self-test pass.

## v1.58.0 — graph height gridlines
The graph gains height gridlines with unit labels (-5, 0, 5, 10, 15) so foot and center heights can be read in MMD units. Xvfb GUI smoke test, headless harness, and self-test pass.

## v1.57.0 — Auto spike repair suggestion
Auto (all) now suggests spike repair from the measured outlier count at threshold 0.3 (gg.vmd: 2 spikes in range, other capture: 5; suggestion is 0.3 when at least 3 are found). Editable confirmation as always; Start frame untouched. Headless harness and self-test pass.

## v1.56.0 — documentation pass
Module docstring and installer README updated to match the tool as it now is: menu bar, spike repair, smart thinning, contact markers, append with morphs, command-line flags, atomic verified saves. Headless harness and self-test pass on both captures.

## v1.55.0 — single version constant, --version
Version lives in one VERSION constant used by the title bar, and the command line answers --version. Verified: --version prints VMD Fixer 1.55.0 and the GUI title matches. Headless harness and self-test pass.

## v1.54.0 — recent models menu
File > Recent models lists the last eight opened PMX models for one-click reload, mirroring Recent motions. Verified under Xvfb with the R1N4 model (ankle 1.005, recorded in settings). Headless harness and self-test pass.

## v1.53.0 — command-line presets and model name
The command line gains --preset NAME (applies a saved GUI preset) and --model-name NAME (writes the model name into the motion header). Verified with a temporary settings file: preset applies, header reads R1N4 Miku, unknown preset errors cleanly. Headless harness and self-test pass.

## v1.52.1 — self-test covers tail remapping
The built-in --selftest now builds a motion with a morph and IK display tail, trims it, and asserts the morph frame shifts 50 -> 40 and the IK section still parses. Guards the v1.52.0 IK record-size fix. Headless harness passes on both captures.

## v1.52.0 — append keeps morphs and camera
Append motion now merges morph/camera/light/self-shadow/IK sections from both files with the second file's frames shifted, instead of dropping them. Also fixed the IK tail record size (21 bytes per entry, not 16): tail remapping previously gave up and copied the whole tail unshifted on files with an IK section, so morph frames did not follow trims. Verified: appended gg + other morph count is 83+106=189, and trimming the other capture keeps morph frames within the new last frame. Headless harness and self-test pass.

## v1.51.0 — save graph image
Tools > Save graph image writes the current graph (curves, cuts, markers, guide) as a PostScript file using only the standard library. Verified under Xvfb with gg.vmd loaded; headless harness and self-test pass.

## v1.50.0 — foot-lock requires a model
Turning on Dynamic foot-lock without a loaded model now warns and switches it back off, instead of silently assuming ankle height 1.0. With a model loaded it stays on. Verified under Xvfb both ways; headless harness and self-test pass.

## v1.49.0 — safer settings file
Settings save atomically (temp file + replace), and a corrupt settings file is moved to .fix-vmd.json.bak instead of being silently overwritten with defaults, so presets are recoverable. Verified with a deliberately broken config; headless harness and self-test pass.

## v1.48.0 — rename and duplicate presets
Presets menu gains Rename preset and Duplicate preset, with the same name validation as saving. Verified the rename helper and GUI startup under Xvfb; headless harness and self-test pass.

## v1.47.0 — command-line stats and cuts
The command line gains --stats (motion stats as JSON, no file written) and --cuts "100-150,600-700" for cut sections. Verified: gg.vmd stats print, and cutting 100-149 plus 200-249 from frames 0-547 gives last frame 447 as expected. Headless harness and self-test pass.

## v1.46.0 — atomic verified saves
Save, batch, append, and command-line output now write to a temp file beside the destination, verify it re-parses, then replace atomically. A crash mid-save cannot leave a half-written motion. Verified: no temp files remain and output last frame is exact. Headless harness and self-test pass on both captures.

## v1.45.0 — foot contact markers
The graph draws orange/blue contact bars along the bottom where each foot is at planted height, toggleable in Options. Both captures produce contact spans for both feet. Headless harness, GUI smoke test, and self-test pass.

## v1.44.0 — smart thinning
Options > Smart thinning keeps local peaks/valleys of body and foot height when thinning, so hops and steps keep their tops. Command line: --smart-thin with --thin. At thin=3 both captures keep more records than plain thinning with exact last frames. Headless harness, GUI smoke test, and self-test pass.

## v1.43.0 — spike repair
New Spike repair slider (0 = off) median-filters one-frame position/rotation glitches: a frame far from its 5-frame median is replaced by the median, normal motion untouched. Wired through Save, batch, presets, settings notes, reset, and --despike on the command line. Synthetic test: a 5-unit one-frame center spike is repaired to 0. Headless harness, GUI smoke test, and self-test pass.

## v1.42.1 — double-click a cut to zoom to it
Double-clicking a cut in the cut list zooms the graph to that section with padding, for checking exactly what is being removed. Xvfb test: cut 100-200 zooms to frames 50-250. Headless harness and self-test pass.

## v1.42.0 — graph click sets cut frames
Ctrl+click on the graph fills the cut start box with that frame; Ctrl+Shift+click fills the cut end box, so sections can be picked visually instead of typing frame numbers. Listed in Keyboard shortcuts. Xvfb test: clicks at two graph positions fill increasing cut frames; headless harness and self-test pass.

## v1.41.0 — output estimate status line
A status line under Save/Batch shows the estimated output length in frames and seconds, plus cut and frozen-removed counts, updating live with Start/End/cuts/speed. Xvfb smoke test shows the estimate for gg.vmd; headless harness and self-test pass.

## v1.40.1 — range validation, carried-center fix
fix() rejects negative or reversed frame ranges with a plain error and Save warns before opening the dialog. A carried-in center bone now uses the Start frame's stabilize adjustment instead of a stale loop variable. Headless harness and self-test pass on both captures.

## v1.40.0 — VMD validation
Opening a non-VMD or truncated file now fails with a plain message (bad header / header promises N bone frames but the file ends early) instead of a struct error or silent garbage. Append validates both inputs; the command line reports the same message and exits cleanly. Verified against a junk file and a truncated gg.vmd; headless harness and self-test pass on both captures.

## v1.39.0 — keyboard shortcuts help
Help > Keyboard shortcuts lists Ctrl+O/S/B/Z/Y, arrow-key and Shift+x10 adjustment, and graph zoom/pan/reset. Xvfb GUI smoke test, headless harness, and self-test pass.

## v1.38.1 — redo cuts
Cut changes can be redone with Ctrl+Y or Edit > Redo cut; adding/removing/resetting/loading cuts clears the redo stack as expected. Xvfb smoke test: cut 100-120, undo to empty, redo restores it. Headless harness and self-test pass on both captures.

## v1.38.0 — menu bar, decluttered preset row
Proper File / Edit / Presets / Tools / Options / Help menu bar. Recent motions, append, settings note, preset export/import, stats, language, guide/note/rename toggles, reset, and settings moved into menus; the preset row now holds only the preset picker, Save preset, and Delete preset (4 widgets, was 13). Open, Auto (all), Save, and Batch stay on the main window. Menus rebuild for recent files, presets, and Japanese UI. Xvfb GUI smoke test passes (menu present, gg.vmd loads, cut/undo work); headless harness and self-test pass on both captures.

## v1.37.0 — save summary
Save dialog now reports frames and file size before -> after.

## v1.36.0 — Auto thinning
Auto (all) also suggests keyframe thinning from keyframe density
(both captures: every 3rd frame). Editable confirmation as always.

## v1.35.0 — Japanese README and Bowlroll text
README-JA.md and BOWLROLL.txt added to the installer kit.

## v1.34.1 — layout fix
Reset button was created before its row existed; moved. GUI smoke
test passes.

## v1.34.0 — reset settings
One-click reset of every slider, checkbox, and cut (cuts remain
undoable).

## v1.33.1 — mirror negative zero
Self-test caught mirrored quaternions writing -0.0 bytes; normalized.

## v1.33.0 — built-in self-test
`python fix-vmd-gui.py --selftest` builds a synthetic motion and
verifies cleaning, foot-lock, double-mirror identity, append, and
stats. Passes.

## v1.32.0 — batch settings notes
Batch clean writes a settings note beside each output, like Save.

## v1.31.0 — graph shows foot-lock
The foot curves and verdict now include dynamic foot-lock
adjustments, so the preview matches the saved result.

## v1.30.0 — rename motion to model
Optional: writes the loaded model's name into the motion header, so
MMD stops warning about a model mismatch.

## v1.29.0 — load settings note
Settings notes can be loaded back, restoring every setting and cut.
Notes now record all current settings. Round-trip verified.

## v1.28.1 — Auto smoothing measured properly
Center-height jitter suggested 0 for both captures; arm/leg rotation
jitter (~0.01) now drives it. Both captures suggest smoothing 2.

## v1.28.0 — Auto smoothing (superseded by v1.28.1)
First attempt based on center height.

## v1.27.0 — strip single-keyframe bones
Optional smaller output: drops the frame-0 model bone list
(gg.vmd 711 -> 671 KB). Those bones return to rest pose.

## v1.26.0 — append motion
Append a second motion after the current one (gg + other capture:
last frame 1877, as expected). Originals never overwritten.

## v1.25.0 — presets cover everything, export/import
Presets now include mirror, speed, stabilize, loop fade, and linear
interpolation, and can be exported/imported as JSON.

## v1.24.0 — command-line mode
Same engine from the terminal with flags for every setting; refuses
to overwrite the input without --force. No arguments still opens
the GUI.

## v1.23.1 — checkbox layout fix
Mirror and Linear interpolation overlapped; separated.

## v1.23.0 — linear interpolation
Optional: sets every interpolation curve linear, which suits
thinned every-frame capture.

## v1.22.0 — motion stats
Length, bones, tracked bones, frozen frames, foot heights, center
travel, file size. gg.vmd: 901 frames, 370 bones, 11 tracked.

## v1.21.0 — loop fade
Blend the last N frames toward the first pose so the motion loops
(center first-last gap 4.31 -> 0.14 at 30 frames on gg.vmd).

## v1.20.0 — center stabilize
Pulls slow sideways center drift toward a rolling median
(gg.vmd center x range 4.36 -> 1.88 at 0.5).

## v1.19.0 — foot-slide lock
Dynamic foot-lock now also locks planted feet sideways to their
run median (planted travel 27.3 -> 10.6 units on gg.vmd).

## v1.18.0 — recent files and shortcuts
Recent-files menu (last 8), Ctrl+O / Ctrl+S / Ctrl+B.

## v1.17.1 — Japanese UI fixes
Language toggle recursion fixed; 34 labels translate and restore.

## v1.17.0 — Japanese UI
Language toggle for the whole interface, remembered in settings.
For Bowlroll distribution.

## v1.16.0 — speed change
0.25x-2x resampling (gg.vmd 547 -> 1094 frames at 0.5x, 274 at 2x,
exact). Duplicate frames at high speed are deduplicated.

## v1.15.0 — mirror left-right
Swap left/right bones, negate x and quaternion y/z. Double-mirror
is byte-identical to the unmirrored output.

## v1.14.2 — thinning keeps morph/camera records
Thinning dropped morph/camera/light records on non-kept frames;
they now land on the nearest kept frame (83 morphs kept at N=3,5).

## v1.14.1 — Save ignored two sliders
Normal Save never passed thinning or center lift (batch did). Fixed,
plus carried-in bones now respect foot-lock floor and center lift.

## v1.14.0 — wording and presentation pass
All interface text rewritten in plain, consistent language: sentence-case
labels ("Start frame", "Foot lift", "Floor level", "Center lift",
"Smoothing (0 = off)"), one ellipsis style, consistent dialog titles,
graph guide rewritten as plain sentences, README updated to match.
Removed the unused Auto-start code — Auto never touches Start frame, and
now the code cannot either. No behavior change: harness output identical
to v1.13.2, GUI smoke test passes.

## v1.13.2 — settings note
Saving also writes `<name>_settings.txt` next to the output (version,
source, every setting, cuts, model, ankle height) so a good result can
be reproduced. Checkbox to turn it off. Verified in the GUI smoke test.

## v1.13.1 — floor warning fixed
The red warning counted any foot at or below planted height as clipping,
so a correct gg.vmd cleanup reported "922 frames still touch the floor".
A foot is now counted only when ankle height + IK offset goes under the
floor. Same settings now report no feet under the floor.

## v1.13.0 — graph markers
Dashed marker at the Auto end suggestion (gg.vmd: frame 548; other
capture: 737), frame number follows the mouse over the graph. View
resets when a new file opens.

## v1.12.1 — cut list: undo, merging, total
Overlapping or touching cuts merge into one section, the cut row shows
the total frames cut, and cuts can be undone (Undo button or Ctrl+Z).
Cutting frames 100–199 from gg.vmd 0–547 gives last frame 447, as expected.

## v1.12.0 — presets
Named presets (foot lift, floor level, center lift, smoothing, thinning,
foot-lock, frozen removal) saved in the settings file — name one after
the model. Save / apply / delete from the preset row.

## v1.11.1 — safer saving, remembers folder and model
Save dialog defaults to `<name>_fixed.vmd`; choosing the original file
asks for confirmation first. Last folder is remembered for file dialogs,
and the last model reloads on startup (shown next to the file name with
its ankle height).

## v1.11.0 — batch clean
"Batch clean…" applies the current settings to several files at once.
Outputs land next to each source as `<name>_fixed.vmd` (numbered if that
exists); originals are never overwritten, End frame is clamped per file,
and failures are reported in the summary instead of stopping the batch.

## v1.10.2 — foot-lock vs floor level
With dynamic foot-lock on, a positive floor level clamped planted feet
back up and left them hovering (other capture: median foot offset stuck
at 0.30). The clamp now never sits above 0 when foot-lock is on; planted
feet settle at offset 0 (ankle height). Median offset 0.30 → 0.00.

## v1.10.1 — center lift
New slider raises/lowers the whole body (センター), with an Auto button
(editable confirmation, like the others) based on the low point of the
dance. Auto suggests 0.0 for gg.vmd and 1.7 for the other capture, whose
body sits low. Included in Auto (all); Start frame still excluded.

## v1.10.0 — keyframe thinning
"Keep every Nth frame" drops keyframes but keeps the frame numbers
spaced out, so timing is unchanged and MMD interpolates. N=3: gg.vmd
6,387 → 2,383 bone frames, last frame still 547, gaps of 3.

## v1.9.1 — frozen detection fixed
Frozen meant "center height step under 0.02 per frame", which flagged
slow dancing: 205 frames of gg.vmd's dance. It now requires the height
to stay within 0.05 total AND the body to stay in place. gg.vmd dance
range: 205 → 43 frames (two genuinely still poses). The other capture's
freeze is found at frames 129–325, matching the manual trim.

## v1.9.0 — smoothing
Optional smoothing slider (0 = off, up to ±4 frames): weighted moving
average of position and rotation per bone, never blending across a cut.
At ±2, frame-to-frame jitter (mean second difference) drops 47% on
gg.vmd and 24% on the other capture, frame counts unchanged.

## v1.8.4 — camera/light/IK sections follow the trim
Morph, camera, light, self-shadow, and IK on/off frame numbers are now
shifted to the trimmed timeline (before Start → frame 0, cut/past End →
dropped). Anything that does not parse cleanly is copied through
untouched. Verified with a synthetic tail and byte-identical tails on
both captures when untrimmed.

## v1.8.3 — trimming no longer drops model bones
Kinect exports put the whole model bone list at frame 0. Trimming the
start deleted all of it: the other capture trimmed 326–740 went from 368
bones to 11. Bones with no keyframe in the kept range now carry their
last pre-Start keyframe in at frame 0. Output is back to 368 bones
(4,565 → 4,922 bone frames), morphs are remapped on every save, not
only when frozen sections are removed.

## v1.8.2 — starting point
The version in use before this run. Preserved unchanged.
