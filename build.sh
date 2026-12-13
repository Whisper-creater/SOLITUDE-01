#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
B="${BLENDER_BIN:-blender}"
mkdir -p renders/B09
"$B" --factory-startup -b concepts/B07/B07_Motion.blend --python-exit-code 1 -P scripts/meteor/b09.py -- master save
"$B" --factory-startup -b concepts/B09/B09_Meteor.blend --python-exit-code 1 -P scripts/meteor/render8.py -- "${OUTPUT_SET:-uhd}" proof "${@:-93}"
