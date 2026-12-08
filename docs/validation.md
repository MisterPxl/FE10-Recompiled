# FE10 port validation protocol

Initial state: every scenario is NOT RUN. No native FE10 build exists in this repository yet.

## Environments and reference

Validate Windows first on the Windows development machine (decision of 1 December 2026), then macOS on the ARM64 Mac. For each session, record: OS/version, architecture, CPU/GPU, controllers, resolution, game version and DOL/REL hashes, port commit, tools and build command. The minimum OS versions and the Windows architectures are still to be decided.

The reference is the original game on a Wii or in Dolphin. For Dolphin, record its version and all relevant settings, with no cheats or modifications; suspicious behaviour in the emulator must be cross-checked before it is treated as the game's ground truth. Dolphin is never the runtime of the validated port.

Every comparison starts from the same game state: difficulty, language, chapter, units, inventories and source save identified. Keep the original saves intact and work on copies. Record the inputs and the comparison points. Do not require the same random outcome if the generator state is not controlled; flag it and compare the observable rules and invariants.

## Scenarios

| ID | Path to run | Pass criterion and evidence |
| --- | --- | --- |
| BUILD-01 | Build from a clean checkout with pinned dependencies and documented local data | Commands and logs kept; native binary for the target architecture; starts without a Wii emulator |
| BOOT-01 | Cold start, initial screens, title screen, new game | Order, text, images and transitions compared with the reference; no hang |
| MENU-01 | Go through the available menus, options, confirmations and cancellations | Focus, navigation, text, values and option persistence conform |
| INPUT-01 | Keyboard and controller: navigation, action, cancel, hold, reconnection | Action mapping documented, no stuck input or incorrect repeat |
| MAP-01 | Load a map, select a unit, inspect its data, move, undo if allowed, end the turn | Terrain, reachable tiles, positions and turn transitions conform; before/after state kept |
| COMBAT-01 | Attack, counterattack, animations, damage, experience, level-up, weapon wear and death where applicable | Forecasts and rules consistent with the reference; screenshots and before/after states, randomness identified |
| FLOW-01 | Dialogue, scripted events, objectives, victory, defeat and moving on to the next chapter | Triggers, progression state and loaded resources conform |
| BASE-01 | Preparations, inventory management and other campaign systems encountered | Actions and persistent effects conform; extend the list as the campaign progresses |
| MEDIA-01 | Music, sound effects, dialogue and cutscenes across several transitions | No missing resource, abnormal cut-off or desynchronisation; comparative audio/video capture |
| SAVE-01 | Create a save, quit completely, relaunch and load | Chapter, units, inventories, relevant options and progression restored; copies and hashes kept |
| SAVE-02 | Use every save/resume mechanism offered by the tested version and difficulty; test several slots if available | Conforming behaviour without overwriting other saves; mechanisms actually available documented |
| DISPLAY-01 | Window, resizing, full screen, focus loss/regain | Readable interface, stable rendering, no hang; timing behaviour documented |
| TIME-01 | Compare movement, animations, turns and cutscenes under several display rates | Simulation speed matches the reference; measurements recorded before any frame-rate change |
| CAMPAIGN-01 | Play a full campaign from start to finish with regular saves and reloads | Log of every chapter, transition and hang; ending reached; last save reloaded |

For each path, specify the concrete steps and the expected results observed on the received version. Do not invent behaviour or the availability of a menu before observing it. The campaign scenarios must be extended to cover the mechanics encountered and the relevant branches. A successful campaign does not automatically certify every difficulty or every regional version.

## Results and evidence

Use [validation-template.md](validation-template.md) as the template; record sessions under `reports/validation/<platform>/<session>/`. Allowed statuses: NOT RUN, BLOCKED, FAILED, PASSED; NOT APPLICABLE requires a justification. The absence of a crash alone is not enough to declare conformance.

For each issue: scenario, reproduction steps, expected/observed, frequency, first affected commit if known, logs and evidence. A crash, save corruption, blocked progression or rule divergence prevents validation of the path concerned.

Raw screenshots, saves and logs stay local. Publish reviewed text summaries in the documentation, with the precise scope of the tests and the open issues.

## Milestones

1. Reference identified and first paths recorded on the original game.
2. Reference reconstruction verified over an explicitly described scope, separate from the PC adaptations.
3. Reproducible native macOS build, startup and first map/combat/save path passed: prototype only.
4. Full campaign and macOS validation matrix run, blocking issues resolved.
5. Reproducible Windows build and validation on Windows, including a full campaign and reloading saves.

Phase 1 requires validation on both chosen platforms. Any untested scope (other architectures, regions, difficulties, peripherals) stays explicitly stated. The editor remains the next phase.
