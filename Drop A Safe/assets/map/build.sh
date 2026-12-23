#!/usr/bin/env bash
# Builds one script, or only the named pieces of it:  bash build.sh tower/Candy CandySlab CandyCore
cd "$(dirname "$0")"; script=$1; shift; ids="$*"
ONLY="${ids// /,}" timeout 170 blender -b --factory-startup -P build.py -- "$script" 2>&1 | grep -E "REPORT|FAILED|Error|line [0-9]+, in <module>|Traceback"
