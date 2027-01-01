# Continue the hosted 5-day and 30-day comparison

Use the existing Windows project with its private response cache, frozen stories, tokenizer, local meter and configured Groq key. A fresh clone lacks these files.

```powershell
Set-Location 'C:\Users\abhis\OneDrive\Desktop\Internship\dubdub'
python -X utf8 -B -u -m v2.operations.worker --groq-free --provider-paced
```

Keep the terminal open and the computer awake. Only run one worker. Do not run the older experiment command alongside it. A second worker exits if the first one holds the lock.

The experiment saves day 5, continues through day 30, trains a separate recent-five comparison and evaluates frozen creators on the same three later dates. It stops on completion. A successful run writes the final table to [PROGRESS.md](../PROGRESS.md).

## Follow the run in another terminal

```powershell
Set-Location 'C:\Users\abhis\OneDrive\Desktop\Internship\dubdub'
Get-Content .\private\v2\worker-status.json
Get-Content .\v2\PROGRESS.md
Start-Process .\v2\live.html
```

Refresh the [dashboard](../live.html) to see saved changes. A status file can outlive a stopped process. Check the listed process ID with Get-Process.

## Pause and restart

Press Ctrl+C in the running terminal. For a hidden process, create the pause file and let the current request finish.

```powershell
New-Item -ItemType File -Path .\private\v2\PAUSE
```

When the worker has stopped, rename the file before resuming with the first command.

```powershell
Rename-Item .\private\v2\PAUSE -NewName ("paused-" + (Get-Date -Format yyyyMMddHHmmss))
```

## Limits and errors

The provider-paced option uses Groq's quota responses in place of the local daily estimate. It retains per-minute pacing and metering. Use it with your free account. The program cannot verify account billing. Omitting that option keeps the original daily budget. Add --check for an offline preflight.

A quota wait saves its wake time. Repeated service errors, invalid credentials, changed inputs or a rejected correction can stop the run. Read [ISSUES.md](../ISSUES.md) before restarting. A cached invalid correction needs investigation. Never delete the cache to replay a wrong guess.

