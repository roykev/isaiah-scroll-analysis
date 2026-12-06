"""Launches the clean run once: strace records every file the process tree opens, GNU time records CPU time and peak memory."""
import json, os, subprocess, sys, time
run = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ev = lambda n: os.path.join(run, 'evidence', n)
assert not os.path.exists(os.path.join(run, 'results')), 'results/ must not exist before a clean run'
command = [sys.executable, '-u', os.path.join(run, 'code', 'zenodo_isaiah.py'),
           '--images-dir', os.path.join(run, 'acquisition', 'extracted', 'images'),
           '--config', os.path.join(run, 'config.json'),
           '--output-dir', os.path.join(run, 'results'),
           '--overlay-dir', os.path.join(run, 'overlays_private'),
           '--run-id', os.path.basename(run)]
wrapper = ['/usr/bin/time', '-v', '-o', ev('gnu_time.txt'), 'strace', '-f', '--seccomp-bpf', '-e', 'trace=open,openat',
           '-o', ev('file_access_strace.txt')]
open(ev('command.txt'), 'w').write("working directory: " + run + "\nenvironment: unchanged (no thread variables set); warnings not suppressed\n"
                                   "wrapper: " + ' '.join(wrapper) + "\ncommand:\n" + ' '.join(command) + "\n")
start = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()); t0 = time.monotonic()
with open(ev('console_log.txt'), 'w') as log:
    status = subprocess.run(wrapper + command, cwd=run, stdout=log, stderr=subprocess.STDOUT).returncode
json.dump(dict(start_utc=start, end_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
               wall_clock_seconds_monotonic=round(time.monotonic() - t0, 2), exit_status=status,
               scope='process launch to exit, including the strace and GNU time wrappers; download and extraction excluded'),
          open(ev('timing_and_exit_status.json'), 'w'), indent=1)
