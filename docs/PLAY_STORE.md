# Publicação na Google Play Store

Guia completo para levar o **Masters of Fight** à Play Store: compatibilidade,
assinatura, build do App Bundle (.aab) e checklist do Play Console.

## 1. Requisitos da Play Store e compatibilidade

| Requisito da Play Store | Configuração do jogo | Status |
|---|---|---|
| Target API 36 (Android 16) | `android.api = 36` em `buildozer.play.spec` | ✅ |
| Android App Bundle (.aab) | `android.release_artifact = aab` | ✅ |
| Assinatura (upload key) | `P4A_RELEASE_*` ou segredos do GitHub | ✅ |
| Suporte a 64 bits | `android.archs = arm64-v8a,armeabi-v7a` | ✅ |
| Permissões justificadas | nenhuma permissão (save interno) | ✅ |

### Por que foi preciso migrar o python-for-android

O APK de teste usa `p4a.branch = v2024.01.21`, que traz o Android Gradle
Plugin **8.1.1** — ele não compila com `compileSdk 36` (máximo 34). A
Play Store exige target API 36, então foi criada uma configuração
separada com o **p4a v2026.05.09**:

| Componente | p4a v2024.01.21 (APK) | p4a v2026.05.09 (Play) |
|---|---|---|
| AGP | 8.1.1 (compileSdk máx. 34) | **8.11.0** (compileSdk 36 ✅) |
| Gradle | 8.0.2 | **8.14.3** |
| NDK | r25b | **r28c** |
| API 36 | ❌ incompatível | ✅ |
| Python do app | 3.12 | 3.14 (host do build: 3.12) |
| JDK | 17 | 17 (mesmo) |

**Nada do que já funciona foi removido**: `buildozer.spec` (APK) e o
workflow `apk.yml` continuam exatamente como estavam. A nova config fica
em `buildozer.play.spec` + `.github/workflows/play-release.yml`.

Versões resumidas: **SDK** commandline-tools + platform android-36 +
build-tools 36.0.0 · **NDK** r28c · **JDK** 17 (Temurin) · **Python** 3.12 ·
**Buildozer** 1.6.0 · **Kivy** 2.3.2.

## 2. Gerar a keystore de upload (uma vez só)

A Play Store usa **Play App Signing**: a Google guarda a chave final e
você envia pacotes assinados com a *upload key*. Gere a sua:

```bash
keytool -genkeypair -v \
  -keystore masters-of-fight-upload.keystore \
  -alias mastersoffight \
  -keyalg RSA -keysize 2048 -validity 10000
```

Guarde senha do keystore, senha da chave e o arquivo `.keystore` em local
**muito** seguro (perder a keystore sem estar no Play App Signing =
impossível atualizar o app). O arquivo é gerado no Java JDK
(`<jdk>/bin/keytool`); no Windows, use o terminal do JDK.

## 3. Configurar os segredos no GitHub

### Jeito fácil: script automático (Windows)

O script `tools/configurar_keystore_windows.bat` faz **tudo** de uma vez:
gerar a keystore (passo 2), converter para base64 e gravar os 4 segredos
direto no repositório via GitHub CLI. Baixe o arquivo (botão *Download
raw file* na página do arquivo no GitHub), coloque numa pasta vazia,
dê dois cliques (ou rode no Prompt de Comando) e siga as instruções.

Requisitos (o próprio script avisa se faltar algo e ensina o comando):

```bat
winget install EclipseAdoptium.Temurin.17.JDK
winget install GitHub.cli
gh auth login
```

Ao final ele mostra `gh secret list` confirmando os 4 segredos e salva
`masters-of-fight-senha.txt` com a senha gerada (se você pedir para o
script gerar). Depois é só disparar o workflow *Build AAB (Play Store)*.

### Jeito manual

Em *Settings → Secrets and variables → Actions → New repository secret*:

| Segredo | Valor |
|---|---|
| `ANDROID_KEYSTORE_BASE64` | conteúdo do `.keystore` em base64 |
| `ANDROID_KEY_ALIAS` | `mastersoffight` (ou o alias que você escolheu) |
| `ANDROID_KEYSTORE_PASSWORD` | senha do keystore |
| `ANDROID_KEY_PASSWORD` | senha da chave |

Para obter o base64:

```bash
base64 -w0 masters-of-fight-upload.keystore        # Linux
certutil -encode arquivo.keystore saida.txt        # Windows (copie o bloco base64)
```

**Sem os segredos**, o workflow ainda roda e publica um `.aab` **não
assinado** — útil para validar a compilação de teste, mas a Play
Console rejeita bundle sem assinatura.

## 4. Gerar o .aab

1. Aba **Actions** → workflow **Build AAB (Play Store)** → **Run workflow**.
2. Ao terminar, baixe o artifact `masters-of-fight-aab` (arquivo
   `mastersoffight-*-release.aab`).
3. O APK de testes continua sendo gerado pelo workflow **Build APK
   (Android)**, sem alterações.

Para gerar localmente (precisa de SDK/NDK configurados):

```bash
ANDROID_PLATFORM=android-36 ANDROID_BUILD_TOOLS=36.0.0 bash tools/prepare_android_sdk.sh
python -c "from buildozer import Buildozer; Buildozer(filename='buildozer.play.spec').run_command(['-v', 'android', 'release'])"
```

(Buildozer 1.6.0 não tem a opção `--spec` na linha de comando; o caminho
do arquivo vai direto no construtor.)

## 5. Checklist do Play Console

1. Criar o app em *All apps → Create app* (tipo **Jogo**, categoria
   adequada, gratuito).
2. **App signing**: aceitar o Play App Signing (padrão) — a chave de
   upload é a keystore do passo 2.
3. Preencher *Store listing*: título, descrição, ícone 512×512 PNG,
   feature graphic 1024×500, e **mínimo 2 screenshots de telefone**.
4. **Content rating** (questionário IARC) e **Data safety**: o jogo não
   coleta dados, não compartilha com terceiros e funciona offline —
   responder "não coleta nenhum dado".
5. **Privacy policy**: URL pública obrigatória (mesmo sem coleta de
   dados). Pode ser uma página no próprio repositório.
6. *Countries/regions* e preços (gratuito).
7. Produção → *Create new release*: subir o `.aab` assinado, nomear a
   versão (ex.: `1.0.0`), notas da versão, e enviar para revisão.
8. Primeira revisão de conta nova pode levar dias; builds de teste
   podem ser distribuídos antes por *Internal testing*.

## 6. Problemas comuns

- **`Target API 36 requires...`** na revisão: confirme que o `.aab` veio
  do workflow *Build AAB (Play Store)*, não de um APK antigo.
- **Bundle não assinado rejeitado**: configure os 4 segredos do passo 3
  e rode o workflow de novo.
- **Versão duplicada**: cada envio precisa de `version` maior que o
  anterior no `buildozer.play.spec` (edite `version = 0.1.0`).
- **`charset-normalizer ... is not a supported wheel on this platform`**:
  bug conhecido do p4a v2026.05.09 — a receita Kivy pede `requests` como
  dependência pure-Python, e o resolvedor do p4a pinna a wheel binária
  Android do `charset-normalizer` no requirements.txt; o pip do venv do
  build (host linux) a rejeita. Contornado com duas camadas (não remova
  nenhuma): `charset-normalizer==3.4.1` (wheel pura `py3-none-any`) no
  `buildozer.play.spec` e `PIP_CONSTRAINT` apontando para
  `patches/p4a-constraints.txt` no workflow *Build AAB (Play Store)*.
- **`Cannot install charset-normalizer 3.5.3 ... and charset-normalizer==3.4.1`**:
  outro sintoma do mesmo p4a — um bug de normalização de nomes em
  `build.py::process_python_modules` (compara `charset_normalizer` contra
  `charset-normalizer`) faz o p4a re-adicionar a URL da versão resolvida
  mesmo com o pacote já pinado nos requirements, gerando duas linhas com
  versões diferentes. O `PIP_CONSTRAINT` do workflow resolve: força a
  resolução para a 3.4.1, então a linha duplicada fica na mesma versão do
  pin e o pip aceita.
- **`.so x86_64` dentro do pacote Android** (ex.: `chardet/models/*.cpython-314-x86_64-linux-gnu.so`):
  o `chardet` 7.x publica wheels binárias mypyc; o pip da instalação real
  (que roda sem flags de plataforma) escolhe a manylinux para o host. O
  `PIP_CONSTRAINT` fixa `chardet==5.2.0` (pura).
- **`ImportError: cannot import name 'capture_logging' from 'pip._internal.utils.logging'`**:
  o p4a reusa o mesmo venv nos dois palcos e roda `pip install -U pip` em
  cada um; com um pip novo no PyPI (26.x) sobre o 25.3 do ensurepip, o
  venv fica com arquivos mistos. O `PIP_CONSTRAINT` mantém `pip<26`.
- **Erro de compilação**: verifique o log do workflow no Actions; as
  causas mais comuns são mudanças de dependência do SDK (o script
  `tools/prepare_android_sdk.sh` fixa versões estáveis de propósito).
