# Masters of Fight

Jogo de luta 2D retrô (8-bit/16-bit) feito em **Python + Kivy**.

- **Plataformas:** Android (APK via Buildozer) e PC (Windows/Linux/Mac).
- **Visual:** sprites pixel-art gerados por código (sem arquivos de imagem).
- **Áudio:** músicas e efeitos chiptune sintetizados na primeira execução.

## Como rodar no PC

```bash
pip install kivy[base]==2.3.2
python main.py
```

Para distribuir como programa de verdade, o workflow **Actions → Build EXE
(Windows)** gera um `MastersOfFight.exe` único (detalhes em
[docs/BUILD_WINDOWS.md](docs/BUILD_WINDOWS.md)); o APK Android fica em
[docs/BUILD_ANDROID.md](docs/BUILD_ANDROID.md).

## Como gerar o APK (Android)

Duas formas, detalhadas em [docs/BUILD_ANDROID.md](docs/BUILD_ANDROID.md):

- **Pelo GitHub Actions** (sem instalar nada): aba **Actions → Build APK
  (Android) → Run workflow**; ao terminar, baixe o artifact
  `masters-of-fight-apk` e instale o `.apk` no celular.
- **Local**: `buildozer android debug` no Linux ou WSL2 (Ubuntu) do Windows.

## Controles

| Ação | Teclado (PC) | Android |
|---|---|---|
| Mover | A/D ou ←/→ | Joystick virtual (esquerda) |
| Pular | W, ↑ ou Espaço | Botão PULO |
| Ataque | J ou Z | Botão ATK |
| Especial | K ou X | Botão ESP |
| Dash/esquiva | L ou C | Botão DASH |
| Defesa | S ou ↓ | Botão DEF (segurar) |
| Pausa | ESC | Botão \|\| |

## Estrutura

```
main.py         # app, loading, transições, fluxo de partidas
characters.py   # 23 personagens, classes, skins, habilidades
combat.py       # combate 1x1 (física, colisões, combos, KO, HUD)
enemy_ai.py     # IA: 4 dificuldades + personalidade por classe
maps.py         # 5 arenas com cenários procedurais
menus.py        # menu, personagem, arena, campanha, ranking, settings
profile.py      # perfil, XP, evolução, habilidades
friends.py      # amigos (modo local) + mensagens predefinidas
clubs.py        # clubes (modo local): cargos, missões, desafios
audio.py        # síntese chiptune + gerenciador de som
settings.py     # configurações persistidas
sprites.py      # sprites pixel-art gerados por código
game_state.py   # save/load JSON e progressão
assets/         # sprites, animações, music, sfx, scenarios (gerados)
docs/MULTIPLAYER.md  # arquitetura online futura
docs/BUILD_ANDROID.md  # guia para gerar o APK
docs/BUILD_WINDOWS.md  # guia para rodar/gerar o EXE
tests/          # testes de lógica (sem interface)
```

## Conteúdo implementado

- **Missões Diárias**: 3 missões por dia geradas pela data (pool fixo,
  sem sorteio pago — lutar, vencer, KOs, especiais, campanha,
  Sobrevivência); recompensa fixa de XP ao completar e renovação
  automática no dia seguinte.
- Modo **Torneio (Copa Masters)**: chave de eliminação com 8 ou 16
  lutadores; dificuldade sobe por rodada (normal → difícil → chefão na
  final); partidas NPC vs NPC simuladas de verdade; derrota elimina.
  Título dá 500 XP + 50 pontos + skin **Torneio** do lutador usado.
- Modo **Sobrevivência**: ondas infinitas com dificuldade crescente
  (normal → difícil → chefão), 20% de vida recuperada por onda, +1 ponto
  de ranking por onda (teto de 10 por partida) e recorde salvo no perfil.
- Modo **Boss Rush**: os 3 chefões em sequência com 30% de vida entre
  lutas; desbloqueia ao completar a Campanha e concede 800 XP + título.
- Combate 1x1 com dano real: alcance, startup/active/recovery, defesa (15% de
  dano), knockback, combos com janela de tempo, energia especial, projéteis
  (magos, dragões, robôs), KO, tempo de round, vitória/derrota/empate,
  revanche.
- IA com **Fácil / Normal / Difícil / Chefão**, personalidade por classe
  (ninja evasivo, guerreiro agressivo, mago de longe, robô defensivo,
  dragão ofensivo, lutador de combos rápidos, zumbi tanque, anjo de
  energia) e chefões com 3 fases.
- 29 personagens em **8 classes** (Guerreiro, Ninja, Mago, Robô, Dragão,
  Lutador, Zumbi, Anjo), 6 skins por personagem (Normal, Evoluída,
  Dourada, Lendária, Torneio, Verão — desbloqueio claro por
  nível/conquista), 3 habilidades passivas por classe, evolução (+5%
  stats por estágio).
- Campanha **Caminho dos Mestres**: 8 fases com diálogos, rivalidades,
  3 chefões exclusivos e recompensas.
- 8 arenas: Cidade Neon, Floresta Antiga, Castelo Sombrio, Cratera do
  Vulcão, Arena Masters, Praia do Pôr do Sol, Cemitério Neblinoso e
  Estação Orbital (gravidade reduzida) — cada uma com trilha e cenário
  próprios.
- Progressão: XP, níveis (jogador e personagem), estatísticas, ranking com
  divisões Bronze → Lenda.
- Social local honesto: amigos e clubes funcionam neste aparelho (sem dados
  online falsos). Arquitetura online real planejada em `docs/MULTIPLAYER.md`.
- Áudio: música do menu, trilha por arena, efeitos de golpe/especial/KO,
  volume separado de música e efeitos, opção de silenciar.

## Gerar APK Android

```bash
pip install buildozer
buildozer android debug
```

Requisitos: Linux/WSL com JDK, Android SDK/NDK (o Buildozer baixa o resto).

## Testes

```bash
python -m pytest tests -q
```
