# Gerando o APK do Masters of Fight

Existem duas formas de gerar o APK. A **Opção A (GitHub Actions)** não exige
nada instalado no seu PC — você só clica num botão e baixa o APK pronto.
A **Opção B (local)** instala o Buildozer no seu computador.

---

## Opção A — Gerar o APK pelo GitHub Actions (recomendada para Windows)

O repositório já tem o workflow **Build APK (Android)**
(`.github/workflows/apk.yml`) que compila o APK na nuvem.

1. Acesse a aba **Actions** do repositório no GitHub.
2. No menu lateral esquerdo, clique em **Build APK (Android)**.
3. Clique em **Run workflow** → escolha a branch `main` → **Run workflow**.
4. Aguarde de 15 a 40 minutos (o primeiro build baixa o Android SDK/NDK,
   os próximos são mais rápidos).
5. Quando terminar, entre na execução e baixe o artifact
   **masters-of-fight-apk** — dentro vem o `mastersoffight-0.1.0-arm64-v8a-debug.apk`
   (e a versão `armeabi-v7a` para celulares mais antigos).

### Instalar no celular

1. Copie o `.apk` para o celular (Drive, cabo USB, etc.).
2. Abra o arquivo; o Android pedirá permissão para **instalar apps de fontes
   desconhecidas** — autorize apenas para o app usado (navegador/Drive).
3. Instale e abra o **Masters of Fight**.

> Este APK é de **debug**: ideal para testar. Para publicar na Play Store,
> siga a seção "APK de release (assinado)" abaixo.

---

## Opção B — Gerar o APK localmente (Linux, ou WSL2 no Windows)

### 1. Preparar o ambiente

No **Windows 10/11**, instale o [WSL2](https://learn.microsoft.com/pt-br/windows/wsl/install)
com Ubuntu e abra o terminal Ubuntu. Depois, dentro dele:

```bash
sudo apt update
sudo apt install -y build-essential git zip unzip openjdk-17-jdk \
  autoconf libtool pkg-config zlib1g-dev libncurses5-dev libncursesw5-dev \
  libtcmalloc-minimal4 libsqlite3-dev libreadline-dev libffi-dev libssl-dev
pip install buildozer
```

### 2. Preparar o SDK (só na primeira vez)

O buildozer.spec vem com `android.skip_update = True` (impede ele de tentar
instalar um build-tools em pré-lançamento que o canal estável não tem), então
os pacotes estáveis precisam estar prontos antes do build:

```bash
bash tools/prepare_android_sdk.sh
```

O script instala licenças, platform-tools, platform android-33 e
build-tools 35.0.0 na pasta que o Buildozer usa.

### 3. Compilar

Na pasta do projeto (com o `buildozer.spec`):

```bash
buildozer android debug
```

O primeiro build demora bastante (30–60 min: baixa o Android NDK e compila
o Python). O APK sai em `bin/*.apk`.

### 4. Instalar no celular conectado (opcional)

Com a **depuração USB** ativada no celular (Opções do desenvolvedor):

```bash
buildozer android deploy run logcat
```

Isso instala o APK, abre o jogo e mostra os logs.

---

## APK de release (assinado) — para publicar

1. Gere uma keystore (guarde-a e as senhas com segurança — **nunca suba no repo**):

```bash
keytool -genkey -v -keystore masters-release.keystore \
  -alias masters -keyalg RSA -keysize 2048 -validity 10000
```

2. Assine o APK de debug ou gere um release:

```bash
buildozer android release
jarsigner -keystore masters-release.keystore \
  bin/mastersoffight-0.1.0-arm64-v8a-release-unsigned.apk masters
zipalign -v 4 bin/mastersoffight-0.1.0-arm64-v8a-release-unsigned.apk \
  MastersOfFight.apk
```

> Na Play Store usa-se `.aab` (`buildozer android release` + `bundletool`),
> mas para distribuição direta o APK assinado já serve.

---

## Problemas comuns

| Problema | Solução |
|---|---|
| `Failed to find package build-tools;38.0.0rc1` | Faltou preparar o SDK: rode `bash tools/prepare_android_sdk.sh` antes do primeiro build |
| `Java version is not valid` | Use o JDK 17: `sudo apt install openjdk-17-jdk` |
| Build trava baixando NDK | É normal na 1ª vez (varios GB); rode de novo se cair |
| Jogo abre e fecha no celular | Rode `buildozer android run logcat` e leia o traceback |
| Sem som | As músicas são geradas na 1ª abertura (tela de carregamento) |
| APK grande | Normal (~30–60 MB): inclui o Python inteiro embutido |
