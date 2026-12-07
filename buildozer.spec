[app]
title = Masters of Fight
package.name = mastersoffight
package.domain = org.mastersoffight
source.dir = .
source.include_exts = py,wav
version = 0.1.0

# assets de música são gerados na 1ª execução (chiptune sintetizado);
# os SFX em assets/sfx/*.wav já são empacotados pelo include_exts acima
source.exclude_dirs = tests,docs,tools,assets/animations,assets/scenarios,assets/sprites,__pycache__

requirements = python3,kivy==2.3.2

orientation = landscape
fullscreen = 0

# cor da tela de abertura (combina com o loading escuro do jogo)
android.presplash_color = #101018
android.allow_backup = True

android.api = 33
android.minapi = 24
android.archs = arm64-v8a,armeabi-v7a

# aceita licenças do SDK automaticamente e não deixa o buildozer "atualizar"
# sozinho para um build-tools em pré-lançamento (38.0.0rc1, indisponível no
# canal estável). Os pacotes estáveis são instalados antes por
# tools/prepare_android_sdk.sh (CI) ou manualmente (docs/BUILD_ANDROID.md)
android.accept_sdk_license = True
android.skip_update = True

# fixa o python-for-android em release estável (o master pode quebrar)
p4a.branch = v2024.01.21

# o jogo não usa câmera, rede, bluetooth nem armazenamento compartilhado:
# o save fica no diretório interno do app (sem permissões especiais)
android.permissions =

[buildozer]
log_level = 2
warn_on_root = 1
