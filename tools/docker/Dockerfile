# The tests' environment of CI (.github/workflows/ci.yml, ubuntu-24.04) for tools/run_tests.sh on a Windows PC:
# tools\docker-tests.ps1 builds this image once and runs every test in it.
FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8 LC_ALL=C.UTF-8 PYTHONIOENCODING=utf-8
# the same packages as ci.yml (mono with Windows Forms, a font, Xvfb + xdotool + a tray, ImageMagick), plus what the
# GitHub runner already has: python3 + pip (lupa), Node (Code.gs, the stats receiver), git (test_release_plan)
RUN apt-get update \
 && apt-get install -y --no-install-recommends mono-devel libmono-system-windows-forms4.0-cil libgdiplus \
      fonts-dejavu-core xvfb xdotool stalonetray imagemagick \
      python3 python3-pip nodejs git ca-certificates \
 && pip install --break-system-packages lupa \
 && git config --global --add safe.directory '*' \
 && rm -rf /var/lib/apt/lists/*
