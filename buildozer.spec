[app]
title = Masters of Fight
package.name = mastersoffight
package.domain = org.mastersoffight
source.dir = .
source.include_exts = py,wav,md
version = 0.1.0

# assets gerados em runtime (wav) — nada precisa empacotar além dos .py
source.exclude_dirs = tests,docs,tools,.git

requirements = python3,kivy==2.3.2

orientation = landscape
fullscreen = 0

android.api = 33
android.minapi = 24
android.archs = arm64-v8a,armeabi-v7a

# áudio em tempo de execução não precisa de permissão especial
android.permissions =

[buildozer]
log_level = 2
warn_on_root = 1
