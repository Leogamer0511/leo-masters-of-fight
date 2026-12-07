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

## 3. Missões Diárias — **Planejado** (prioridade média)
- 3 missões por dia, geradas deterministicamente pela data (sem
  aleatoriedade paga): ex. "Vença 2 lutas", "Acerte 5 especiais",
  "Complete 1 fase de campanha".
- Recompensa fixa por missão: XP do jogador + XP do personagem usado.
- Novas telas: lista de missões no menu e banner de conclusão.
- **Esforço estimado:** médio. Precisa de contador diário no
  `game_state.py` (data no save) e ganchos nos pontos onde os eventos
  acontecem (já existem: vitórias, especiais, campanha).

## 4. Novas Classes e Personagens — **Planejado** (prioridade média)
- Classes candidatas: Lutador (boxe, combos curtos), Zumbi (vida alta,
  lento), Anjo (suporte: ganha energia ao defender).
- Meta: 6 personagens novos (2 por classe), cada um com paleta própria,
  especial temático e habilidades da classe.
- O sistema já é expansível: basta adicionar entradas em `characters.py`
  e um mapa base em `sprites.py` (nada mais muda).
- **Esforço estimado:** baixo por personagem; balanceamento é o trabalho
  real (usar os testes de simulação de luta para calibrar).

## 5. Novas Arenas e Skins — **Planejado** (prioridade média)
- Arenas candidatas: **Praia** (pôr do sol, palmeiras), **Cemitério**
  (neblina, lápides), **Espaço** (estrelas, gravidade de pulo reduzida).
- Skins: paleta temática por temporada para todos os personagens,
  desbloqueio claro (conquista fixa, nunca aleatório).
- Cada arena nova = entrada em `maps.py` com paleta + estilo de fundo +
  trilha sintetizada própria.
- **Esforço estimado:** baixo/médio. A arena de "gravidade reduzida" é o
  único item com mudança de mecânica (constante de pulo por arena).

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
