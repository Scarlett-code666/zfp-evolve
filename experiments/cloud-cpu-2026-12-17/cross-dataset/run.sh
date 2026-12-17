#!/usr/bin/env bash
set -uo pipefail
cd "$(dirname "$0")"
for cmd in 'zfp TCf48' 'zfp miranda nyx cesm' 'sperr miranda' 'falcon miranda' 'sperr nyx' 'falcon nyx' 'sperr cesm' 'falcon cesm' 'sperr --guard cesm'; do
 echo "BEGIN $cmd $(date -u +%FT%TZ)"
 taskset -c 0 python3 -u run_cross.py $cmd
 echo "END $cmd ($?) $(date -u +%FT%TZ)"
done
