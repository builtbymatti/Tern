#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PATH="$PWD/../.blood/bin:$HOME/.blood/bin:$PATH"
stage=$(mktemp -d ./.build.XXXXXX)
trap 'rm -rf "$stage"' EXIT
bundle="$stage/Tern.app"
mkdir -p "$bundle/Contents/MacOS" "$bundle/Contents/Resources"
cp Info.plist "$bundle/Contents/"
cp Resources/* "$bundle/Contents/Resources/"
# The engine is a program of its own inside the app. What it cannot survive, the window does.
(cd engine && blood build --release --opt 3 -o "../$bundle/Contents/MacOS/tern-engine")
blood build --release --opt 3 -o "$bundle/Contents/MacOS/Tern"
codesign --force --sign - --identifier org.ternpdf.Tern.engine "$bundle/Contents/MacOS/tern-engine"
codesign --force --sign - "$bundle"
codesign --verify --strict "$bundle"
if [ -d Tern.app ]; then mv Tern.app "$stage/previous.app"; fi
mv "$bundle" Tern.app
