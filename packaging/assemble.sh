#!/usr/bin/env bash
# Run via npm run package after the Tauri release build and PyInstaller smoke test.
source "$(dirname "$0")/../scripts/lib.sh"
cd "$ROOT"
umask 022
version=$(python3 packaging/version.py)
base="jarvis-ai_${version}_amd64"
out="$ROOT/dist/ubuntu"
work="$ROOT/build/packaging"
mkdir -p "$out" "$work"
stage=$(mktemp -d "$work/stage.XXXXXXXX")
trap 'rm -rf -- "$stage"' EXIT
app="$stage/AppDir"
prefix="$app/usr"
tauri=apps/desktop/src-tauri

# A plain `cargo build --release` leaves a shell without the embedded frontend (no custom-protocol
# feature) that loads the dev server URL and shows "Connection refused". Only package a shell built by
# `tauri build` that embeds every asset referenced by the current frontend build.
shell_bin="$tauri/target/release/jarvis-desktop"
[[ -f apps/desktop/dist/index.html ]] || die "Frontend build missing; run scripts/build-production.sh first"
mapfile -t assets < <(grep -oE 'assets/[A-Za-z0-9._-]+\.(js|css)' apps/desktop/dist/index.html | sort -u)
((${#assets[@]})) || die "No frontend assets referenced by apps/desktop/dist/index.html"
for asset in "${assets[@]}"; do
  grep -qaF "$asset" "$shell_bin" ||
    die "$shell_bin does not embed $asset; rebuild it with scripts/build-production.sh (tauri build), not cargo build"
done

# Build once for both formats. The executable finds the frozen sidecar relative to /proc/self/exe.
install -Dm755 "$tauri/target/release/jarvis-desktop" "$prefix/bin/jarvis-ai"
mkdir -p "$prefix/lib/jarvis-ai"
cp -a "$work/frozen/jarvis-backend" "$prefix/lib/jarvis-ai/sidecar"
install -Dm644 packaging/jarvis-ai.desktop "$prefix/share/applications/jarvis-ai.desktop"
install -Dm644 packaging/ai.jarvis.desktop.metainfo.xml "$prefix/share/metainfo/ai.jarvis.desktop.metainfo.xml"
install -Dm644 packaging/NOTICE "$prefix/share/doc/jarvis-ai/copyright"
for pair in '32x32 32' '128x128 128' '128x128@2x 256' 'icon 512'; do
  read -r icon size <<<"$pair"
  install -Dm644 "$tauri/icons/$icon.png" "$prefix/share/icons/hicolor/${size}x${size}/apps/jarvis-ai.png"
done
install -Dm644 packaging/jarvis-ai.service "$prefix/lib/systemd/user/jarvis-ai.service"
chmod -R go-w "$app"
[[ -z $(find "$app" -perm /6000 -print -quit) ]] || die "SUID/SGID payload detected"
[[ -z $(find "$app" -xtype l -print -quit) ]] || die "Broken link in sidecar"
mkdir "$app/DEBIAN"
cat > "$app/DEBIAN/control" <<CONTROL
Package: jarvis-ai
Version: $version
Architecture: amd64
Section: utils
Priority: optional
Maintainer: JARVIS AI Maintainers <maintainers@jarvis-ai.local>
Installed-Size: $(du -sk "$prefix" | cut -f1)
Depends: libc6 (>= $(getconf GNU_LIBC_VERSION | cut -d' ' -f2)), libwebkit2gtk-4.1-0, libgtk-3-0t64, libayatana-appindicator3-1, libsecret-1-0, libdbus-1-3, libsqlite3-0, libsndfile1, pipewire-bin, pipewire-pulse, wireplumber, ffmpeg, tesseract-ocr, xdg-desktop-portal, xdg-desktop-portal-gnome, bubblewrap
Recommends: gnome-shell-extension-appindicator, tesseract-ocr-hin
Suggests: ollama
Description: Local-first personal AI desktop assistant
 Chat, voice, personal knowledge and approval-gated desktop automation.
CONTROL
dpkg-deb -Zzstd -z9 --threads-max=3 --root-owner-group --build "$app" "$stage/$base.deb"

# The Type 2 runtime locates the SquashFS directly after its ELF image.
# Pin the non-rolling upstream release and fail closed even for a cached runtime.
runtime="$work/runtime-x86_64"
if [[ ! -f "$runtime" ]]; then
  curl --proto '=https' --proto-redir '=https' -fsSL --retry 3 \
    https://github.com/AppImage/type2-runtime/releases/download/20251108/runtime-x86_64 -o "$stage/runtime"
  mv "$stage/runtime" "$runtime"
fi
echo "2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d  $runtime" | sha256sum --check --status || die "Unexpected AppImage runtime hash"
mv "$app/DEBIAN" "$stage/control"
mv "$prefix/lib/systemd" "$stage/systemd"
install -m755 packaging/AppRun "$app/AppRun"
ln -s usr/share/applications/jarvis-ai.desktop "$app/jarvis-ai.desktop"
ln -s usr/share/icons/hicolor/512x512/apps/jarvis-ai.png "$app/jarvis-ai.png"
ln -s jarvis-ai.png "$app/.DirIcon"
mksquashfs "$app" "$stage/rootfs" -comp zstd -processors 3 -noappend -all-root -no-xattrs -no-progress
cat "$runtime" "$stage/rootfs" > "$stage/$base.AppImage"
chmod 755 "$stage/$base.AppImage"

cd "$stage"
for file in "$base.deb" "$base.AppImage"; do
  (( $(stat -c%s "$file") <= 350000000 )) || die "$file exceeds the release size budget"
done
sha256sum "$base.deb" "$base.AppImage" > SHA256SUMS
python3 "$ROOT/packaging/smoke.py" "$version"
# Never carry a previous signature forward after a rebuild.
if [[ -e "$out/SHA256SUMS.asc" || -e "$out/$base.AppImage.sig" ]]; then
  die "Archive signed artifacts in $out before rebuilding"
fi
mv -- "$base.deb" "$base.AppImage" SHA256SUMS "$out/"
info "Local unsigned artifacts in $out"
cat "$out/SHA256SUMS"
