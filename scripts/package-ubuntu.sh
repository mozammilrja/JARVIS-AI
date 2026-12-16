#!/usr/bin/env bash
# Build both Linux artifacts from one staged, relocatable prefix. No install hooks or elevation.
source "$(dirname "$0")/lib.sh"
cd "$ROOT"
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-$(git log -1 --format=%ct)}"
for tool in curl mksquashfs dpkg-deb desktop-file-validate appstreamcli; do
  command -v "$tool" >/dev/null || die "Missing $tool (see docs/13-deployment/UBUNTU-PACKAGING.md)"
done
desktop-file-validate packaging/jarvis-ai.desktop
appstreamcli validate --no-net packaging/ai.jarvis.desktop.metainfo.xml
bash scripts/build-production.sh
bash packaging/assemble.sh
