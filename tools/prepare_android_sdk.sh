#!/usr/bin/env bash
# Prepara o Android SDK com build-tools ESTÁVEIS na pasta que o Buildozer usa.
#
# Por que este script existe: o Buildozer, ao atualizar o SDK sozinho, escolhe
# o build-tools mais novo listado — hoje um pré-lançamento (38.0.0rc1) que o
# canal estável do sdkmanager não instala. Por isso o buildozer.spec usa
# android.skip_update = True e este script instala tudo que o build precisa:
# licenças aceitas, platform-tools, platform android-33 e build-tools 35.0.0.
#
# Uso: bash tools/prepare_android_sdk.sh
#
# Parametrizável por variáveis de ambiente (padrões = config do APK):
#   ANDROID_PLATFORM=android-36 ANDROID_BUILD_TOOLS=36.0.0 \
#     bash tools/prepare_android_sdk.sh
set -euo pipefail

SDK_DIR="${SDK_DIR:-$HOME/.buildozer/android/platform/android-sdk}"
BUILD_TOOLS="${ANDROID_BUILD_TOOLS:-35.0.0}"
PLATFORM="${ANDROID_PLATFORM:-android-33}"

mkdir -p "$SDK_DIR"

if [ ! -x "$SDK_DIR/tools/bin/sdkmanager" ]; then
  echo "Baixando Android commandline-tools..."
  curl -fsSL -o "$SDK_DIR/clt.zip" \
    "https://dl.google.com/android/repository/commandlinetools-linux-6514223_latest.zip"
  unzip -q "$SDK_DIR/clt.zip" -d "$SDK_DIR"
  rm -f "$SDK_DIR/clt.zip"
fi

SDKM="$SDK_DIR/tools/bin/sdkmanager"

echo "Aceitando licenças do Android SDK..."
# o `yes` termina com broken pipe quando o sdkmanager encerra — é o esperado
yes | "$SDKM" --sdk_root="$SDK_DIR" --licenses > /dev/null || true

echo "Instalando platform-tools, $PLATFORM e build-tools $BUILD_TOOLS..."
"$SDKM" --sdk_root="$SDK_DIR" \
  "platform-tools" "platforms;$PLATFORM" "build-tools;$BUILD_TOOLS"

echo "SDK pronto em $SDK_DIR (build-tools $BUILD_TOOLS, $PLATFORM)"
