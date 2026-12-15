#!/bin/bash
# Inside the tests container (tools\docker-tests.ps1): the repository comes read-only at /src; copy it and run every
# test as CI does, so that nothing is written into the working tree on Windows.
set -e
mkdir -p /work
tar -C /src --exclude=./dist -cf - . | tar -C /work -xf -
cd /work
exec bash tools/run_tests.sh "$@"
