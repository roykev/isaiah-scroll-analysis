"""
Launches the analysis once and records the command, working directory, UTC start and end, monotonic wall-clock
time around the whole Python process, its exit status, and (through GNU time) peak resident memory and CPU time.
Standard output and standard error go, combined, to evidence/console_log.txt.
"""
import json, os, subprocess, sys, time

run = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ev = lambda name: os.path.join(run, 'evidence', name)
command = [sys.executable, '-u', '-W', 'ignore', os.path.join(run, 'code', 'scroll_lines_v4.py'),
           '--image', os.path.join(run, 'input', 'Great_Isaiah_Scroll.jpg'),
           '--columns-dir', os.path.join(run, 'columns'),
           '--output-dir', os.path.join(run, 'results'),
           '--baseline-dir', '/home/roy/FS/git/PythonProject/line_level_output']
env = dict(os.environ, MPLBACKEND='Agg')
open(ev('command.txt'), 'w').write(
    "working directory: " + run + "\n"
    "environment additions: MPLBACKEND=Agg (matplotlib writes files without a display)\n"
    "interpreter flag -W ignore: suppresses Python warnings on the console (does not change computations)\n"
    "wrapped by: /usr/bin/time -v -o evidence/gnu_time.txt (GNU time; measures the Python process)\n"
    "command:\n" + ' '.join(command) + "\n")
assert not os.path.exists(os.path.join(run, 'columns')) and not os.path.exists(os.path.join(run, 'results'))

start_utc = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
t0 = time.monotonic()
with open(ev('console_log.txt'), 'w') as log:
    process = subprocess.Popen(['/usr/bin/time', '-v', '-o', ev('gnu_time.txt')] + command, cwd=run, env=env,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in process.stdout:
        log.write(line)
        log.flush()
        sys.stdout.write(line)
    status = process.wait()
elapsed = time.monotonic() - t0
json.dump(dict(start_utc=start_utc, end_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
               wall_clock_seconds_monotonic=round(elapsed, 2), exit_status=status,
               scope="process launch to process exit: splitting the image into columns, analysis, figures and all exports; "
                     "obtaining the image is excluded",
               exit_status_note="status of the Python process as passed through by GNU time"),
          open(ev('timing_and_exit_status.json'), 'w'), indent=1)
print(f"exit status {status}; {elapsed:.1f} s")
