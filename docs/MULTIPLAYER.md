# Multiplayer online — arquitetura planejada (NÃO implementado ainda)

> **Aviso honesto:** o multiplayer online **não está implementado nem
> testado**. Nenhuma parte do jogo afirma o contrário. Amigos, clubes e
> ranking hoje são 100% locais. Este documento planeja a versão online
> futura de forma realista.

## 1. Visão geral

```
+----------------+        HTTPS/WSS         +---------------------+
| App Kivy       | <-----------------------> | Servidor de jogo    |
| (Android/PC)   |                           | (API REST + WebSocket)|
+----------------+                           +----------+----------+
        |                                               |
        | save local (offline-first)                    |
        v                                               v
+----------------+                            +------------------+
| save.json      |                            | Banco de dados   |
| (atual)        |                            | (PostgreSQL)     |
+----------------+                            +------------------+
```

O jogo continua **offline-first**: tudo que existe hoje funciona sem
servidor. O online entra como camada opcional, sincronizando progresso e
permitindo partidas 1v1.

## 2. Contas e autenticação

- **Registro:** e-mail + senha (hash Argon2/bcrypt no servidor) ou login
  por Google Play Games (Android) / conta local elevada a conta online.
- **Token:** JWT curto (15 min) + refresh token; guardado no armazenamento
  seguro do aparelho (Keystore no Android).
- **Anti-cheat básico:** resultados de partida ranqueada são validados no
  servidor (seed compartilhada + replay de inputs).

## 3. Servidor

- **Stack sugerida:** FastAPI (Python) + WebSocket para partidas; hospedado
  em qualquer VPS/container (Docker).
- **Serviços:**
  - `/auth/*` — registro, login, refresh.
  - `/profile/*` — perfil, XP, estatísticas (sincronização do save).
  - `/match/*` — matchmaking por divisão de ranking (Bronze→Lenda),
    convites de amigos, salas 1v1.
  - `/friends/*` — adicionar/remover amigos, status online real,
    mensagens predefinidas (as mesmas de hoje, sem chat aberto).
  - `/clubs/*` — clubes: criação, cargos (Líder/Oficial/Membro), missões,
    ranking de clubes, desafios entre clubes.

## 4. Banco de dados (PostgreSQL)

Tabelas principais:

- `players(id, handle, pass_hash, level, xp, points, wins, losses, ...)`
- `characters(player_id, char_id, level, xp, evolution, skins, skills)`
- `friends(player_id, friend_id, status)` — status: pending/accepted
- `clubs(id, name, points)`, `club_members(club_id, player_id, role)`
- `matches(id, p1, p2, winner, seed, inputs_p1, inputs_p2, played_at)`
- `messages(match_id/sender, preset_id)` — só IDs de mensagens predefinidas

## 5. Partidas online 1v1 (modelo determinístico)

- **Modelo:** lockstep leve — o servidor distribui os **inputs** de ambos
  com seed comum; cada cliente simula o combate localmente (o motor de
  `combat.py` já é determinístico se o frame-step for fixo).
- **Tick:** 30 Hz de troca de inputs via WebSocket; rollback simples de
  2–3 frames se necessário (implementação futura).
- **Desync guard:** hash do estado a cada 60 frames; divergência encerra a
  partida como inválida (sem pontos).

## 6. Ranking sincronizado

- Pontos por vitória/derrota idênticos ao modo local (25/-10), validados no
  servidor.
- Divisões Bronze → Prata → Ouro → Platina → Diamante → Mestre → Lenda.
- Matchmaking busca oponentes com até ±150 pontos; fora do horário de pico,
  amplia a faixa.

## 7. Convites

- Convite de amizade por apelido único (handle).
- Convite de partida: servidor notifica via WebSocket; aceito → sala 1v1
  com seed aleatória e arena escolhida pelo anfitrião.

## 8. Plano de implementação por etapas

1. **Etapa 1 (contas):** API de auth + sincronização de perfil.
2. **Etapa 2 (social):** amigos online reais + mensagens predefinidas.
3. **Etapa 3 (partidas):** salas 1v1 com troca de inputs (WebSocket).
4. **Etapa 4 (competitivo):** ranking sincronizado + matchmaking.

Cada etapa só passa a aparecer na UI do jogo depois de **implementada e
testada** — sem dados falsos ou simulados.
