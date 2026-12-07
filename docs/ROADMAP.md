# ROADMAP — Masters of Fight

Planejamento oficial das próximas funcionalidades. As seis ideias abaixo
foram aprovadas no planejamento (jogador + assistente) e estão ordenadas
por prioridade sugerida. Multiplayer online tem planejamento separado em
[docs/MULTIPLAYER.md](MULTIPLAYER.md) e não aparece nesta lista.

Legenda de status: **Planejado** → Em desenvolvimento → Concluído

---

## 1. Modo Torneio / Copa — **Concluído** ✅ (prioridade alta)
- Chave de 8 ou 16 lutadores; oponentes sorteados entre desbloqueados.
- Dificuldade cresce a cada rodada (normal → difícil → chefão na final,
  com chefão real de fases).
- Tela de bracket (Oitavas/Quartas/Semifinal/Final) com vencedores e botão
  JOGAR na partida do jogador; opção de abandonar.
- Partidas NPC vs NPC simuladas de verdade (Fighter + AIBrain headless),
  sem resultados falsos.
- Derrota elimina na hora; o torneio em andamento fica só em memória
  (sair do jogo encerra a chave — indicado na tela).
- Recompensa fixa do título: 500 XP + 300 XP do personagem + 50 pontos +
  skin **Torneio** para o lutador usado (sem sorteio).
- **Implementado em:** `main.py` (`start_tournament`, `_simulate_match`,
  `_advance_tournament`), `menus.py` (`TournamentScreen`), skin
  "torneio" em `characters.py`, `tournament_wins` em `game_state.py`.
  Testes em `tests/test_tournament.py`.

## 2. Modo Sobrevivência — **Concluído** ✅ (prioridade alta)
- Ondas infinitas de oponentes; a vida recupera apenas 20% entre ondas.
- Energia especial carrega por onda; dificuldade escala por onda.
- Contador de recorde local (melhor onda) salvo no perfil.
- Recompensa: 1 ponto de ranking por onda vencida (teto de 10 por partida
  para não substituir o ranking de vitórias).
- **Esforço estimado:** baixo/médio. É um loop de `start_vs` com estado
  entre lutas (vida parcial) — pequenas mudanças em `FightView` e `main`.
- **Implementado em:** `main.py` (`start_survival`, `_run_advance`),
  `combat.py` (`p1_hp_frac`), botão no menu + seleção de arena em modo
  sobrevivência. Testes em `tests/test_runs.py`.

## 3. Missões Diárias — **Concluído** ✅ (prioridade média)
- 3 missões por dia, geradas deterministicamente pela data (seed = data,
  sem aleatoriedade paga), escolhidas de um pool fixo e transparente:
  lutas vencidas, KOs, especiais, fase de campanha, onda de Sobrevivência
  e lutas em qualquer modo.
- Recompensa fixa por missão: XP do jogador + 60% em XP do personagem
  usado, concedida automaticamente ao completar.
- Tela própria no menu (MISSÕES DIÁRIAS) com progresso, status e
  contador de concluídas; reinicia sozinha no dia seguinte.
- **Implementado em:** `game_state.py` (`DAILY_POOL`,
  `ensure_daily_missions`, `daily_progress`), ganchos em `main.py`
  (`_daily_from_result`, campanha e Sobrevivência),
  `menus.py` (`DailyMissionsScreen`). Testes em `tests/test_daily.py`.

## 4. Novas Classes e Personagens — **Concluído** ✅ (prioridade média)
- 3 classes novas: **Lutador** (boxe, combos curtos, range curto),
  **Zumbi** (vida alta, lento, defesa sólida), **Anjo** (energia alta,
  especiais-projétil de longo alcance).
- 6 personagens novos (2 por classe), total de **29 personagens em 8
  classes**: Dante (free), Rocco (nível 3 do jogador), Grom (free),
  Morgana (6 vitórias), Seraph (free), Lumen (fase 4 da campanha).
- 3 habilidades passivas por classe nova (mods já existentes), sprite
  base próprio por classe (`sprites.py`: BASE_BOXER, BASE_ZOMBIE,
  BASE_ANGEL) e personalidade de IA por classe (`enemy_ai.py`).
- **Implementado em:** `characters.py`, `sprites.py`, `enemy_ai.py`.
  Testes em `tests/test_classes.py` (inclui simulação de luta das
  classes novas contra IA).

## 5. Novas Arenas e Skins — **Concluído** ✅ (prioridade média)
- **3 arenas novas** (total de 8): **Praia do Pôr do Sol** (sol baixo,
  mar ondulando, palmeiras), **Cemitério Neblinoso** (lápides, árvores
  mortas, neblina em camadas) e **Estação Orbital** (estrelas
  cintilantes, planeta e **gravidade reduzida** — pulos bem mais altos
  via `gravity_mul` da arena aplicado aos dois lutadores).
- Trilha sintetizada própria para cada arena (`audio.py`).
- **Skin temática Verão** para todos os 29 personagens (paleta
  turquesa/areia), desbloqueio fixo e claro: melhor onda de
  Sobrevivência ≥ 5. Sem sorteio.
- **Implementado em:** `maps.py` (3 arenas + estilos), `combat.py`
  (`gravity_mul` no Fighter/FightView), `audio.py` (3 trilhas),
  `characters.py` (skin Verão). Testes em `tests/test_arenas.py`.

## 6. Boss Rush — **Concluído** ✅ (prioridade baixa)
- Desbloqueia ao completar a Campanha (Caminho dos Mestres).
- Os 3 chefões (Mestre Sombra, Grão-Mestre Otto e OMEGA) em sequência,
  sem pausa, com 30% de vida recuperada entre lutas.
- Recompensa: skin Lendária liberada + título no perfil.
- **Esforço estimado:** baixo. É um fluxo fixo encadeando os chefões com
  estado de vida compartilhado.
- **Implementado em:** `main.py` (`start_boss_rush`, `RUN_BOSSES`),
  desbloqueio ao completar a Campanha, recompensa: 800 XP + título
  "Caçador de Chefões" no perfil. Testes em `tests/test_runs.py`.

---

## Ordem de implementação sugerida

| Etapa | Itens | Motivo |
|---|---|---|
| 1 | Sobrevivência + Boss Rush | Esforço baixo, reuso direto do combate |
| 2 | Torneio / Copa | Alto valor de replay; tela nova de bracket |
| 3 | Missões Diárias | Precisa de contadores diários no save |
| 4 | Arenas e Skins | Conteúdo leve, ótimo para variar o visual |
| 5 | Novas Classes | Última, para usar o balanceamento maduro |

Cada item só entra no jogo depois de **implementado e testado** — nada é
anunciado antes de funcionar.
