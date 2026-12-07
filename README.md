# Basketball Scoreboard

A full-screen basketball scoreboard for gyms that don't have one. Run it on an iPad or laptop, mirror it to a TV, and plug in a Bluetooth PA for the horn.

**Open it:** https://dconder.github.io/basketball-scoreboard/

On an iPad, open the link in Safari, then tap **Share → Add to Home Screen**. Open the new **Scoreboard** icon once while you have internet: it saves itself on the iPad and from then on opens full screen and works with no internet at all. (⚙ Settings shows "✓ Saved for offline use" once it's ready.)

Whenever the app is opened with internet it loads the latest version; with no internet it opens the saved copy.

## What it does

- Score, game clock (tenths under a minute), period, team fouls with bonus (5 a quarter by default), fouls by player number, possession arrow
- Timeouts: 3 full (60 s) and 2 short (30 s) per team by default, with a countdown timer on the board
- Break and halftime timers
- Undo for everything
- A classic buzzer at 0:00, plus an arena-style horn: a short blast when a timeout or break ends, and a HORN button that sounds exactly as long as you hold it
- Everything is adjustable in ⚙ Settings: team names and colors, period length, fouls, timeouts, horn volume and Bluetooth delay

## Using it

- **Score:** tap the top half to add, the bottom half to subtract. Press and hold to type a number.
- **Fouls:** tap FOUL, type the player number on the keypad, then Add foul. Tap a team's FOULS on the board to see and fix every player's fouls.
- **Fix anything:** ✎ Edit game changes scores, team fouls, timeouts left, period and possession. Undo takes back any change.
- **Team name:** tap it to change the name and color.
- **Clock:** tap to start/stop. When stopped, tap **✎ EDIT TIME** to set it.
- **Timeout / break timer:** tap to stop/resume. When stopped, tap **✎ EDIT** to change or end it.
- **Possession:** tap the arrow.

The game is saved on the device, so a reload or a locked screen doesn't lose the score.

## Files

- `index.html` is the whole app, with the sounds built in. `sw.js` and `manifest.webmanifest` make it installable and offline; `icon-*.png` come from `tools/make-icon.py`.
- `tools/make-horn.py` generates the buzzer and horn (original sounds, no recordings). `tools/embed-sounds.py` puts the WAVs from `sounds/` into `index.html`.
