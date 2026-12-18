# Sidecall

[Today’s picks](https://zeyz.github.io/sidecall/) · [Game board](https://zeyz.github.io/sidecall/#lineup) · [Writer records](https://zeyz.github.io/sidecall/#records) · [Publication records](https://zeyz.github.io/sidecall/?groupby=site#records)

Compare published sports picks at the exact line, follow each selection back to the article and check the results once games finish. [How the numbers work](https://zeyz.github.io/sidecall/guide.html)

A mobile-friendly board of upcoming sports picks. No odds, accounts, or trading links.

For GitHub Pages, use Settings → Pages → GitHub Actions as the source. Push to main or run Refresh Sidecall from Actions. The workflow checks the next 24 hours twice an hour. Schedules can be delayed. Only public/ is deployed.

For development, use Python 3.11+ on Linux with timezone data. Run python3 -m unittest, python3 collect.py, then python3 -m http.server 8000 --directory public. Open http://localhost:8000.

The collector matches ESPN schedules to dated articles with explicit picks. Sources can deny access. League coverage and parsing are incomplete. Counts indicate distinct matched authors per exact line, never win probability. A dated starting snapshot is included. The browser removes games at their scheduled start. No account credentials are required.

## Views and tracking
The Game board orders every selection by local start time. The ticker jumps to its source. The Records view groups by writer or outlet. #lineup and #records open those views directly. ESPN and Dimers projections use a separate Forecast market. Sports Mole score predictions are also separate. Feed availability depends on the slate and publication access.

Run python3 records.py after collection to capture current pregame lines. The scheduled workflow reads and updates the records branch via a fast-forward Git push, writing only history.json. First observation per event, writer and market is frozen. Final scores use ESPN. Voids and pushes do not enter the win rate. This is a record of captured picks only, not profit or a lifetime record.