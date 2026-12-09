@echo off
setlocal EnableExtensions
title Masters of Fight - Keystore da Play Store

REM ============================================================
REM  MASTERS OF FIGHT - Gerar keystore e configurar segredos
REM  (Google Play Store - build AAB assinado no GitHub Actions)
REM
REM  Este script faz tudo para voce, no Windows:
REM    1. Gera a keystore de upload com o keytool do JDK
REM    2. Converte o arquivo para base64 (certutil)
REM    3. Grava os 4 segredos no repositorio GitHub (gh CLI)
REM
REM  Requisitos (instale com "winget install <pacote>" se faltar):
REM    - JDK 17: winget install EclipseAdoptium.Temurin.17.JDK
REM    - GitHub CLI: winget install GitHub.cli
REM
REM  Guarde o arquivo masters-of-fight-upload.keystore gerado
REM  aqui na pasta e a senha em local MUITO seguro.
REM ============================================================

echo.
echo ============================================================
echo   MASTERS OF FIGHT - keystore da Play Store
echo ============================================================
echo.

REM ---- 1. Verificar ferramentas --------------------------------

where keytool >nul 2>&1
if errorlevel 1 (
    echo [ERRO] keytool nao encontrado no PATH.
    echo.
    echo Instale o JDK 17 com este comando e rode este script de novo
    echo em um terminal NOVO:
    echo.
    echo     winget install EclipseAdoptium.Temurin.17.JDK
    echo.
    pause
    exit /b 1
)

where gh >nul 2>&1
if errorlevel 1 (
    echo [ERRO] GitHub CLI ^(gh^) nao encontrado no PATH.
    echo.
    echo Instale com este comando e rode este script de novo em um
    echo terminal NOVO:
    echo.
    echo     winget install GitHub.cli
    echo.
    pause
    exit /b 1
)

gh auth status >nul 2>&1
if errorlevel 1 (
    echo [ERRO] O gh nao esta logado na sua conta GitHub.
    echo.
    echo Rode este comando e siga as instrucoes ^(escolha GitHub.com,
    echo HTTPS, Login with a web browser^), depois rode este script de novo:
    echo.
    echo     gh auth login
    echo.
    pause
    exit /b 1
)
echo [OK] keytool e gh encontrados, e voce esta logado no GitHub.
echo.

REM ---- 2. Repositorio -----------------------------------------

set "GH_REPO=Leogamer0511/leo-masters-of-fight"
echo Repositorio alvo dos segredos: %GH_REPO%
echo    ^(para usar outro, edite a linha "set GH_REPO" deste arquivo^)
echo.

REM ---- 3. Senha do keystore ------------------------------------

echo A senha vai aparecer na tela durante a execucao - normal.
echo Use SOMENTE letras e numeros, sem espacos, 6 ou mais caracteres.
echo Anote em um papel: sem essa senha NAO da para atualizar o app!
echo.
set "KS_PASS="
set /p KS_PASS=Digite a senha do keystore e aperte Enter, ou SO Enter para o script gerar uma forte: 
if "%KS_PASS%"=="" (
    for /f "usebackq delims=" %%i in (`powershell -NoProfile -Command "-join ((48..57)+(65..90)+(97..122) | Get-Random -Count 24 | ForEach-Object {[char]$_})"`) do set "KS_PASS=%%i"
    echo.
    echo [OK] Senha forte gerada automaticamente (veja o resumo no final).
)
echo.

REM ---- 4. Gerar a keystore --------------------------------------

if exist masters-of-fight-upload.keystore (
    echo [AVISO] Ja existe um masters-of-fight-upload.keystore nesta pasta.
    echo Ele sera renomeado para .bak para nao ser perdido.
    ren masters-of-fight-upload.keystore masters-of-fight-upload.keystore.bak >nul
)

echo Gerando a keystore (isso pode demorar alguns segundos)...
keytool -genkeypair -v ^
    -keystore masters-of-fight-upload.keystore ^
    -alias mastersoffight ^
    -keyalg RSA -keysize 2048 -validity 10000 ^
    -storepass "%KS_PASS%" -keypass "%KS_PASS%" ^
    -dname "CN=Masters of Fight, O=Leogamer, C=BR"
if errorlevel 1 (
    echo [ERRO] O keytool falhou. Se a senha tiver simbolos, rode de novo
    echo usando so letras e numeros.
    pause
    exit /b 1
)
echo.
echo [OK] Keystore criada: masters-of-fight-upload.keystore

REM Guardar a senha num arquivo para consulta futura
> masters-of-fight-senha.txt echo Aliase:        mastersoffight
>> masters-of-fight-senha.txt echo Keystore:      masters-of-fight-upload.keystore
>> masters-of-fight-senha.txt echo Senha:         %KS_PASS%
echo [OK] Senha anotada em: masters-of-fight-senha.txt

REM ---- 5. Converter para base64 ---------------------------------

certutil -encode masters-of-fight-upload.keystore keystore-b64.txt >nul
if errorlevel 1 (
    echo [ERRO] Falhou ao converter a keystore para base64.
    pause
    exit /b 1
)

REM Limpar cabecalhos BEGIN/END e quebras de linha (o segredo deve
REM conter apenas o bloco base64 puro)
powershell -NoProfile -Command "(Get-Content 'keystore-b64.txt' | Where-Object { $_ -notmatch 'CERTIFICATE' -and $_.Trim() -ne '' }) -join '' | Set-Content -NoNewline -Encoding ASCII 'keystore-b64-clean.txt'"
if errorlevel 1 (
    echo [ERRO] Falhou ao limpar o base64 com o PowerShell.
    pause
    exit /b 1
)
del keystore-b64.txt >nul 2>&1
echo [OK] Base64 pronto (keystore-b64-clean.txt).

REM ---- 6. Gravar os 4 segredos no GitHub -------------------------

echo.
echo Gravando os 4 segredos no repositorio %GH_REPO%...
echo.

gh secret set ANDROID_KEYSTORE_BASE64 --repo "%GH_REPO%" < keystore-b64-clean.txt
if errorlevel 1 goto :falha_segredo
echo [OK] ANDROID_KEYSTORE_BASE64

gh secret set ANDROID_KEY_ALIAS --repo "%GH_REPO%" --body "mastersoffight"
if errorlevel 1 goto :falha_segredo
echo [OK] ANDROID_KEY_ALIAS

gh secret set ANDROID_KEYSTORE_PASSWORD --repo "%GH_REPO%" --body "%KS_PASS%"
if errorlevel 1 goto :falha_segredo
echo [OK] ANDROID_KEYSTORE_PASSWORD

gh secret set ANDROID_KEY_PASSWORD --repo "%GH_REPO%" --body "%KS_PASS%"
if errorlevel 1 goto :falha_segredo
echo [OK] ANDROID_KEY_PASSWORD

echo.
echo ============================================================
echo  TUDO PRONTO! Segredos cadastrados no repositorio:
echo ============================================================
echo.
gh secret list --repo "%GH_REPO%"
echo.
echo Resumo (guarde com cuidado):
echo    Keystore : masters-of-fight-upload.keystore
echo    Aliase   : mastersoffight
echo    Senha    : %KS_PASS%
echo.
echo PROXIMO PASSO: no GitHub, va em Actions -^> Build AAB (Play Store)
echo -^> Run workflow. O bundle agora sai ASSINADO.
echo.
pause
exit /b 0

:falha_segredo
echo.
echo [ERRO] Falhou ao gravar um dos segredos. Verifique se voce tem
echo permissao de admin no repositorio e se o gh esta logado na conta
echo certa (gh auth status). Rode o script de novo depois de corrigir.
echo.
pause
exit /b 1
