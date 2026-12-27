# How the LAPTOP002 skill was used for the sports car film

**Period**: 2026-12-26 23:45 to 2026-12-27 08:18 (local time), 8 h 32 min
**Skill**: `use-laptop002-via-ssh`, its script `ssh_laptop002.py`

## 1. Result

- 47 transfers succeeded: 21 uploads and 26 downloads.
- 712 file copies moved: 332 up and 380 down. A file sent ten times counts ten times.
- 457.7 MB moved: 2.9 MB up (1.0 MB after compression) and 454.9 MB down.
- Transfers took 46.8 minutes, 9% of the period. About 7 minutes of that ran while LAPTOP002 was also busy with a job.
- Every completed transfer passed its SHA-256 check. None needed a retry, a restart or the scp fallback.
- One download of 72.7 MB (7.9 minutes) was an unnecessary repeat. That was Claude's mistake, not the skill's.

## 2. Evidence

The time was measured, not estimated. The script writes a log for every run in `/tmp/ssh-laptop002-<start time>.log`. For a transfer it records the number of files, the size, the seconds and the checksum result.

- **Transfer time** (44.4 min) is the sum of the seconds the script reported.
- **Total time** (46.8 min) runs from the start time in the log's name to the last write to the log. It also covers starting up, listing and checking files on LAPTOP002. It is accurate to about one second per transfer.
- **Cross-check**: 21 of the 47 transfers are also visible in the session record, all with identical numbers. The other 26 are only in the logs, because their output was not shown.
- **Not recorded**: the logs do not name the files. The purposes in the table come from the session's commands.
- **Left out**: two later logs (12:01 and 13:37) that this session did not create.

## 3. Where the time went

| Purpose | Transfers | Files | MB | Seconds |
|---|---|---|---|---|
| 13 repaired frames, fetched twice | 2 | 26 | 145.4 | 912 |
| Film without sound, two versions | 2 | 2 | 132.1 | 647 |
| Blender file | 1 | 1 | 85.9 | 366 |
| Test images and check frames | 14 | 103 | 31.5 | 275 |
| Scripts, uploaded | 21 | 332 | 2.9 | 248 |
| Motion preview (frames and video) | 2 | 241 | 21.7 | 111 |
| Single full-size frames | 5 | 7 | 38.3 | 108 |
| **Total** | **47** | **712** | **457.7** | **2666** |

Running jobs took far longer than moving files: the final render alone took 6 h 22 min, and all other remote commands together about 33 min.

## 4. Speed compared with what the skill says

| | The skill says | Measured |
|---|---|---|
| Small uploads | "seconds" | 7 to 24 s, middle value 10.6 s |
| Large uploads | about 10 KB/s | not tested; the largest was 57 KB compressed |
| Downloads | about ten times faster, so about 100 KB/s | 188 KB/s overall; 155 to 235 KB/s for most large ones, 900 KB/s once |

Upload time did not depend on size: 13 KB took 10 to 24 s and 57 KB took 7 s. Nearly all of it is fixed cost, probably from connecting, starting PowerShell and checking the files. Even a trivial remote command took about 3 s.

## 5. Quality

### Worked well
- **Correct files**: 47 of 47 completed transfers matched their checksums.
- **Stable connection**: one connection stayed open for 6 h 22 min during the final render and ended normally.
- **Survives a restart here**: when the app quit during the preview, the log said the job might still be running. It was: all 240 frames were there afterwards.
- **Clear progress**: long downloads reported about every 15 seconds.

### Problems in the skill
1. **Logs overwrite each other.** The default log name only goes down to the second, so jobs started together share one file. This happened three times and cost 5 of 91 logs. Nothing was lost, because the output was also saved elsewhere.
2. **A pattern like `f000[1-6].png` fails with a wrong message.** The script only understands `*` and `?`. It answered "no such file" although the files existed, and the instructions do not mention the limit.
3. **A missing file is reported like a broken transfer.** Both end with exit code 74, for which the skill says to run the command again. That cannot help when the file does not exist.
4. **No warning about relative paths.** Blender on LAPTOP002 saved to `C:\out` when given a relative path, which the skill's own rules forbid. The four images and the empty folder were removed.
5. **Hard to audit.** There is no running total and no list of file names, and the logs sit in `/tmp`, which a reboot can clear.
6. **Download speed is understated** by about half.

### Not tested by this job
Resuming a broken transfer, automatic retry, the scp fallback, large uploads, and damaged files. The code handles them, but nothing went wrong that would have used it. The skill's folder contains no automated tests.

## 6. Where Claude did not use the skill well

- **Fetched the same 13 frames twice** (second time: 72.7 MB, 7.9 min). One script had already downloaded them and the next did it again. Unlike large uploads, downloads do not skip files that are already here.
- **Hid exit codes** by shortening the output with `| tail -1`. A failed download could have gone unnoticed; later checks of the files covered this.
- **Ran 8 downloads over 5 MB in the foreground**, although the skill asks for the background. No harm came of it.
- **Did not use `--log` or `--metrics-out`**, which the skill recommends for jobs. Session and admin status were checked separately.

## 7. Failed calls

| Time | What happened | Cause |
|---|---|---|
| 23:59 | "no such file" for the car images | relative path, images went to `C:\out` |
| 00:41 | download failed, folder missing | the render before it had stopped on an error in Claude's script |
| 01:22 | "no such file" for `f000[1-6].png` | pattern not supported (problem 2) |

## 8. Suggested changes, most useful first

1. Give every run its own log name, for example by adding the process number.
2. Reject or support `[...]` patterns, and give "file not found" its own exit code.
3. Skip downloads whose file is already here with the same checksum.
4. Keep one permanent usage list: date, direction, file names, size, seconds, result.
5. Correct the download speed, and add the warning about relative paths.

## 9. Every transfer

| # | Start | Direction | Files | MB | Seconds | What |
|---|---|---|---|---|---|---|
| 1 | 23:58:29 | up | 5 | 0.04 | 23.7 | scripts |
| 2 | 00:01:17 | up | 5 | 0.04 | 10.0 | scripts |
| 3 | 00:01:39 | down | 4 | 4.69 | 10.6 | car test images |
| 4 | 00:14:08 | up | 8 | 0.07 | 8.4 | scripts |
| 5 | 00:14:32 | down | 6 | 8.32 | 100.8 | robot test images |
| 6 | 00:16:57 | up | 8 | 0.07 | 13.3 | scripts |
| 7 | 00:17:20 | down | 3 | 0.33 | 4.0 | test images |
| 8 | 00:20:37 | up | 11 | 0.10 | 10.0 | scripts |
| 9 | 00:21:03 | down | 30 | 0.64 | 13.0 | transformation test images |
| 10 | 00:25:35 | up | 15 | 0.14 | 17.9 | scripts |
| 11 | 00:26:33 | down | 12 | 1.26 | 5.6 | test images |
| 12 | 00:28:01 | up | 16 | 0.15 | 14.6 | scripts |
| 13 | 00:28:55 | down | 12 | 1.32 | 12.5 | test images |
| 14 | 00:30:23 | up | 16 | 0.15 | 8.7 | scripts |
| 15 | 00:31:28 | down | 12 | 1.44 | 5.1 | test images |
| 16 | 00:31:50 | up | 16 | 0.15 | 16.2 | scripts |
| 17 | 00:36:28 | down | 3 | 8.61 | 70.3 | test images |
| 18 | 00:38:41 | up | 18 | 0.16 | 7.9 | scripts |
| 19 | 00:40:35 | down | 3 | 1.57 | 24.5 | test images |
| 20 | 00:41:29 | up | 18 | 0.16 | 10.6 | scripts |
| 21 | 00:42:55 | up | 18 | 0.16 | 8.7 | scripts |
| 22 | 00:43:42 | down | 3 | 0.54 | 10.8 | test images |
| 23 | 00:44:09 | up | 18 | 0.16 | 11.3 | scripts |
| 24 | 01:06:48 | up | 19 | 0.16 | 21.6 | scripts |
| 25 | 01:07:09 | down | 240 | 14.76 | 74.3 | motion preview, 240 small frames |
| 26 | 01:08:46 | up | 19 | 0.16 | 12.8 | scripts |
| 27 | 01:09:56 | down | 6 | 1.05 | 5.8 | check frames |
| 28 | 01:10:06 | down | 1 | 6.89 | 36.2 | preview video |
| 29 | 01:11:03 | up | 20 | 0.16 | 10.6 | scripts |
| 30 | 01:12:05 | down | 4 | 0.77 | 4.8 | check frames |
| 31 | 01:12:31 | up | 20 | 0.16 | 13.2 | scripts |
| 32 | 01:15:37 | down | 1 | 85.91 | 366.0 | Blender file |
| 33 | 01:23:07 | down | 1 | 4.82 | 13.1 | one full-size frame |
| 34 | 07:35:45 | down | 1 | 65.94 | 324.3 | film, first version |
| 35 | 07:42:33 | up | 20 | 0.16 | 6.8 | scripts |
| 36 | 07:43:15 | down | 4 | 0.80 | 3.3 | check frames |
| 37 | 07:43:32 | up | 20 | 0.16 | 7.4 | scripts |
| 38 | 07:44:27 | down | 2 | 11.34 | 12.6 | full-size frames |
| 39 | 07:44:43 | up | 20 | 0.16 | 7.1 | scripts |
| 40 | 07:45:41 | down | 2 | 11.34 | 32.0 | full-size frames |
| 41 | 07:46:37 | down | 1 | 5.30 | 6.6 | one full-size frame |
| 42 | 07:46:47 | down | 1 | 5.50 | 43.8 | one full-size frame |
| 43 | 07:48:08 | up | 22 | 0.17 | 7.0 | scripts |
| 44 | 07:52:27 | down | 1 | 0.16 | 3.8 | test image from the .blend |
| 45 | 07:55:22 | down | 13 | 72.70 | 441.9 | 13 repaired frames |
| 46 | 08:02:50 | down | 13 | 72.70 | 470.3 | the same 13 frames again |
| 47 | 08:12:12 | down | 1 | 66.18 | 322.2 | film, repaired version |