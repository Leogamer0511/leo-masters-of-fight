# Gerando o EXE do Masters of Fight (Windows)

O jogo já roda direto do código em qualquer PC (`python main.py`), mas para
distribuir como programa de verdade (sem exigir Python instalado) compilamos
um **`.exe` único com o PyInstaller**. Existem duas formas:

---

## Opção A — Gerar o EXE pelo GitHub Actions (sem instalar nada)

O workflow **Build EXE (Windows)** (`.github/workflows/exe.yml`) compila o
`.exe` num runner Windows real.

1. Aba **Actions** → **Build EXE (Windows)** → **Run workflow** (branch padrão)
2. Aguarde ~10–20 min
3. Baixe o artifact **masters-of-fight-exe** — dentro vem o
   **`MastersOfFight.exe`** (arquivo único, ~40–60 MB)

Basta dar dois cliques no `.exe` para jogar. Não precisa de instalação.

---

## Opção B — Rodar do código (bom para desenvolver/testar)

1. Instale o [Python 3.12](https://www.python.org/downloads/) (marque
   "Add Python to PATH")
2. No terminal, na pasta do projeto:

```bat
pip install kivy[base]==2.3.2
python main.py
```

## Opção C — Gerar o EXE localmente

Com o Python 3.12 instalado e dentro da pasta do projeto:

```bat
pip install kivy[base]==2.3.2 pyinstaller
pyinstaller --noconfirm --clean --onefile --windowed --name MastersOfFight main.py
```

O arquivo sai em `dist\MastersOfFight.exe`.

---

## Onde ficam os dados do jogo no PC

| Item | Local |
|---|---|
| Save (progresso) | `C:\Users\<você>\.masters_of_fight\save.json` |
| Músicas geradas | `C:\Users\<você>\.masters_of_fight\music\` |
| Efeitos sonoros | `C:\Users\<você>\.masters_of_fight\sfx\` |

Para zerar o jogo, apague a pasta `.masters_of_fight`.

---

## Problemas comuns

| Problema | Solução |
|---|---|
| `exe` abre e fecha na hora | Rode do código (`python main.py`) e leia o traceback; geralmente é antivírus ou GPU sem OpenGL |
| Antivírus reclama do `.exe` | Comum com PyInstaller onefile; adicione exceção ou use a Opção B |
| Sem som | As músicas são geradas na 1ª execução (tela de carregamento); confira o volume na tela Configurações |
| Tela preta | Atualize o driver da placa de vídeo (Kivy precisa de OpenGL 2+) |
