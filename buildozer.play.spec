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

# charset-normalizer fixado: é dependência transitiva do `requests`
# (python_depends da receita Kivy no p4a v2026.05.09) e tem dois problemas
# de resolução nesse p4a: (1) sem restrição, o resolvedor escolhe a wheel
# BINÁRIA Android do 3.5.3 (cp314-android_24_arm64_v8a) no palco arm64-v8a,
# rejeitada pelo pip do host; (2) um bug de normalização de nomes
# (hífen vs underscore em build.py::process_python_modules) faz o p4a
# re-adicionar a URL da versão resolvida mesmo com o pacote já nos
# requirements, o que conflitaria 3.4.1 vs 3.5.3. O pin aqui + o
# PIP_CONSTRAINT no play-release.yml (patches/p4a-constraints.txt, que
# também fixa chardet 5.2.0 pura e pip<26) mantêm tudo consistente.
requirements = python3,kivy==2.3.2,charset-normalizer==3.4.1

orientation = landscape
fullscreen = 0

# cor da tela de abertura (combina com o loading escuro do jogo)
android.presplash_color = #101018
android.allow_backup = True

# ============================================================
# SPEC DA GOOGLE PLAY STORE (não afeta o buildozer.spec do APK)
#
# Por que esta spec existe:
#   - A Play Store exige target API 36 (Android 16) para novas
#     versões. O p4a v2024.01.21 (usado no buildozer.spec) usa
#     AGP 8.1.1, que só compila até compileSdk 34.
#   - Esta spec usa o p4a v2026.05.09, que traz AGP 8.11.0 +
#     Gradle 8.14.3 (compileSdk 36 OK) e recomenda o NDK r28c.
#   - A Play Store aceita apenas Android App Bundle (.aab).
#
# Como usar (Buildozer 1.6.0 não tem a opção --spec na CLI):
#   python -c "from buildozer import Buildozer; \
#     Buildozer(filename='buildozer.play.spec').run_command(['-v', 'android', 'release'])"
#
# O buildozer.spec (APK de teste) permanece intacto até esta
# configuração ser validada. O workflow .github/workflows/
# play-release.yml automatiza este build no GitHub Actions.
# ============================================================

# API alvo exigida pela Play Store (Android 16)
android.api = 36
android.minapi = 24
android.archs = arm64-v8a,armeabi-v7a

# NDK recomendado pelo p4a v2026.05.09 (RECOMMENDED_NDK_VERSION)
android.ndk = 28c

# aceita licenças do SDK automaticamente e não deixa o buildozer
# "atualizar" sozinho (os pacotes estáveis são instalados antes por
# tools/prepare_android_sdk.sh com ANDROID_PLATFORM=android-36
# e ANDROID_BUILD_TOOLS=36.0.0)
android.accept_sdk_license = True
android.skip_update = True

# p4a com AGP 8.11.0: suporta compileSdk 36 (exigência da Play Store)
p4a.branch = v2026.05.09

# Play Store recebe apenas .aab; o APK de teste continua no buildozer.spec
android.release_artifact = aab

# assinatura do bundle (opcional): se estas variáveis de ambiente
# estiverem definidas, o Gradle assina o bundle com o keystore de
# "upload key" (recomendado usar o Play App Signing da Google):
#   P4A_RELEASE_KEYSTORE / P4A_RELEASE_KEYALIAS /
#   P4A_RELEASE_KEYSTORE_PASSWD / P4A_RELEASE_KEYALIAS_PASSWD
# Sem elas, o workflow gera um .aab não assinado (serve para o
# build de teste; a Play Console rejeita bundle sem assinatura).

# o jogo não usa câmera, rede, bluetooth nem armazenamento compartilhado:
# o save fica no diretório interno do app (sem permissões especiais)
android.permissions =

[buildozer]
log_level = 2
warn_on_root = 1
