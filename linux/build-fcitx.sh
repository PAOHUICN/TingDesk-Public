#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
pkg-config --atleast-version=5.1.0 Fcitx5Core || { echo 'Install pkg-config and the Fcitx5 development packages.';exit 1; }
c++ -std=c++20 -O2 -fPIC -shared voice.cpp -o newvoice.so $(pkg-config --cflags --libs Fcitx5Core)
mv newvoice.so libtingdesk.so
