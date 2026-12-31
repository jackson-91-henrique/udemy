/* Space Invaders: jogo em <canvas> com JavaScript puro. */
(() => {
  "use strict";

  const root = document.querySelector("[data-scores-url]");
  const canvas = document.getElementById("game");
  if (!root || !canvas) return; // página sem o jogo

  const ctx = canvas.getContext("2d");
  const W = canvas.width;
  const H = canvas.height;
  const SCORES_URL = root.dataset.scoresUrl;

  const $ = (id) => document.getElementById(id);
  const ui = {
    score: $("score"),
    lives: $("lives"),
    best: $("best"),
    overlay: $("overlay"),
    title: $("overlay-title"),
    text: $("overlay-text"),
    startBtn: $("start-btn"),
    name: $("player-name"),
    status: $("save-status"),
    board: $("leaderboard"),
  };

  const CFG = {
    rows: 5,
    cols: 10,
    alienW: 34,
    alienH: 24,
    gapX: 16,
    gapY: 14,
    points: [30, 20, 20, 10, 10], // por fileira, de cima para baixo
    colors: ["#f472b6", "#a78bfa", "#60a5fa", "#34d399", "#facc15"],
    playerW: 46,
    playerH: 18,
    playerSpeed: 340, // px por segundo
    shotSpeed: 520,
    enemyShotSpeed: 200,
    lives: 3,
  };

  const stars = Array.from({ length: 80 }, () => ({
    x: Math.random() * W,
    y: Math.random() * H,
    r: Math.random() * 1.3 + 0.2,
  }));
  const keys = new Set();
  let game = null;
  let running = false;
  let lastTime = 0;
  let best = 0;

  // ---------- utilidades ----------
  const clamp = (v, min, max) => Math.min(max, Math.max(min, v));
  const hit = (a, b) =>
    a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y;
  const alienRect = (g, a) => ({
    x: g.fleet.x + a.dx,
    y: g.fleet.y + a.dy,
    w: CFG.alienW,
    h: CFG.alienH,
  });
  const playerRect = (g) => ({
    x: g.player.x,
    y: g.player.y,
    w: CFG.playerW,
    h: CFG.playerH,
  });

  // ---------- estado da partida ----------
  function createBarriers() {
    const blocks = [];
    for (let b = 0; b < 4; b++) {
      for (let row = 0; row < 5; row++) {
        for (let col = 0; col < 8; col++) {
          if (row >= 3 && col >= 2 && col <= 5) continue; // abertura inferior
          blocks.push({ x: 80 + b * 180 + col * 10, y: H - 160 + row * 10, w: 10, h: 10 });
        }
      }
    }
    return blocks;
  }

  function newGame(level, prev) {
    const aliens = [];
    for (let r = 0; r < CFG.rows; r++) {
      for (let c = 0; c < CFG.cols; c++) {
        aliens.push({
          dx: c * (CFG.alienW + CFG.gapX),
          dy: r * (CFG.alienH + CFG.gapY),
          row: r,
        });
      }
    }
    return {
      level,
      score: prev ? prev.score : 0,
      lives: prev ? prev.lives : CFG.lives,
      barriers: prev ? prev.barriers : createBarriers(),
      player: { x: W / 2 - CFG.playerW / 2, y: H - 56 },
      aliens,
      fleet: { x: 40, y: 70, dir: 1 },
      stepTimer: 0,
      enemyTimer: 1200,
      shot: null,
      enemyShots: [],
    };
  }

  function fleetBox(g) {
    let minX = Infinity;
    let maxX = -Infinity;
    let maxY = -Infinity;
    for (const a of g.aliens) {
      minX = Math.min(minX, a.dx);
      maxX = Math.max(maxX, a.dx);
      maxY = Math.max(maxY, a.dy);
    }
    return {
      left: g.fleet.x + minX,
      right: g.fleet.x + maxX + CFG.alienW,
      bottom: g.fleet.y + maxY + CFG.alienH,
    };
  }

  // Quanto menos alienígenas restam, mais rápido eles avançam.
  function stepDelay(g) {
    const ratio = g.aliens.length / (CFG.rows * CFG.cols);
    return Math.max(60, 110 + ratio * 420 - (g.level - 1) * 60);
  }

  function stepFleet(g) {
    const STEP = 12;
    const box = fleetBox(g);
    const atEdge = g.fleet.dir > 0 ? box.right + STEP > W - 16 : box.left - STEP < 16;
    if (atEdge) {
      g.fleet.dir *= -1;
      g.fleet.y += 22; // desce ao bater na borda
    } else {
      g.fleet.x += g.fleet.dir * STEP;
    }
  }

  function hitBarrier(g, r) {
    const i = g.barriers.findIndex((b) => hit(r, b));
    if (i < 0) return false;
    g.barriers.splice(i, 1);
    return true;
  }

  function fire() {
    if (game.shot) return; // um tiro por vez
    game.shot = {
      x: game.player.x + CFG.playerW / 2 - 2,
      y: game.player.y - 12,
      w: 4,
      h: 12,
    };
  }

  // Retorna "over", "next" ou null.
  function update(g, dt) {
    const s = dt / 1000;
    const dir =
      (keys.has("ArrowRight") || keys.has("d") ? 1 : 0) -
      (keys.has("ArrowLeft") || keys.has("a") ? 1 : 0);
    g.player.x = clamp(g.player.x + dir * CFG.playerSpeed * s, 0, W - CFG.playerW);

    // tiro do jogador
    if (g.shot) {
      g.shot.y -= CFG.shotSpeed * s;
      if (g.shot.y + g.shot.h < 0 || hitBarrier(g, g.shot)) g.shot = null;
    }
    if (g.shot) {
      const i = g.aliens.findIndex((a) => hit(g.shot, alienRect(g, a)));
      if (i >= 0) {
        g.score += CFG.points[g.aliens[i].row];
        g.aliens.splice(i, 1);
        g.shot = null;
      }
    }

    // tiros dos alienígenas
    g.enemyTimer -= dt;
    if (g.enemyTimer <= 0 && g.aliens.length) {
      const a = g.aliens[Math.floor(Math.random() * g.aliens.length)];
      g.enemyShots.push({
        x: g.fleet.x + a.dx + CFG.alienW / 2 - 2,
        y: g.fleet.y + a.dy + CFG.alienH,
        w: 4,
        h: 12,
      });
      g.enemyTimer = 900 + Math.random() * 900;
    }
    g.enemyShots = g.enemyShots.filter((b) => {
      b.y += CFG.enemyShotSpeed * s;
      if (b.y > H || hitBarrier(g, b)) return false;
      if (hit(b, playerRect(g))) {
        g.lives -= 1;
        return false;
      }
      return true;
    });

    // movimento da frota
    g.stepTimer += dt;
    if (g.aliens.length && g.stepTimer >= stepDelay(g)) {
      g.stepTimer = 0;
      stepFleet(g);
    }

    if (g.lives <= 0) return "over";
    if (!g.aliens.length) return "next";
    if (fleetBox(g).bottom >= g.player.y) return "over"; // alienígenas tocaram a nave
    return null;
  }

  // ---------- desenho ----------
  function drawAlien(x, y, color) {
    const w = CFG.alienW;
    const h = CFG.alienH;
    ctx.fillStyle = color;
    ctx.fillRect(x + 4, y, w - 8, h - 8); // corpo
    ctx.fillRect(x, y + 6, w, 8); // ombros
    ctx.fillRect(x + 2, y + h - 8, 6, 8); // perna esquerda
    ctx.fillRect(x + w - 8, y + h - 8, 6, 8); // perna direita
    ctx.fillStyle = "#0b1020";
    ctx.fillRect(x + 9, y + 7, 5, 5); // olhos
    ctx.fillRect(x + w - 14, y + 7, 5, 5);
  }

  function draw(g) {
    const sky = ctx.createLinearGradient(0, 0, 0, H);
    sky.addColorStop(0, "#050816");
    sky.addColorStop(1, "#1a0b3b");
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, W, H);

    ctx.fillStyle = "rgba(255, 255, 255, 0.75)";
    for (const s of stars) {
      ctx.beginPath();
      ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
      ctx.fill();
    }

    ctx.fillStyle = "#22c55e"; // barreiras
    for (const b of g.barriers) ctx.fillRect(b.x, b.y, b.w, b.h);

    for (const a of g.aliens) {
      const r = alienRect(g, a);
      drawAlien(r.x, r.y, CFG.colors[a.row]);
    }

    // nave
    const p = g.player;
    ctx.save();
    ctx.shadowColor = "#22d3ee";
    ctx.shadowBlur = 18;
    ctx.fillStyle = "#22d3ee";
    ctx.beginPath();
    ctx.moveTo(p.x + CFG.playerW / 2, p.y);
    ctx.lineTo(p.x + CFG.playerW, p.y + CFG.playerH);
    ctx.lineTo(p.x, p.y + CFG.playerH);
    ctx.closePath();
    ctx.fill();
    ctx.restore();

    // tiros
    ctx.save();
    ctx.shadowBlur = 10;
    ctx.shadowColor = "#fde047";
    ctx.fillStyle = "#fde047";
    if (g.shot) ctx.fillRect(g.shot.x, g.shot.y, g.shot.w, g.shot.h);
    ctx.shadowColor = "#f87171";
    ctx.fillStyle = "#f87171";
    for (const s of g.enemyShots) ctx.fillRect(s.x, s.y, s.w, s.h);
    ctx.restore();
  }

  function syncHud() {
    ui.score.textContent = game.score;
    ui.lives.textContent = Math.max(0, game.lives);
  }

  function showOverlay(title, text, buttonLabel) {
    ui.title.textContent = title;
    ui.text.textContent = text;
    ui.startBtn.textContent = buttonLabel;
    ui.overlay.hidden = false;
  }

  // ---------- ciclo do jogo ----------
  function frame(now) {
    const dt = Math.min(now - lastTime, 50); // evita saltos ao voltar para a aba
    lastTime = now;
    const status = update(game, dt);
    if (status === "over") return endGame();
    if (status === "next") game = newGame(game.level + 1, game);
    draw(game);
    syncHud();
    requestAnimationFrame(frame);
  }

  function start() {
    if (running) return;
    game = newGame(1, null);
    running = true;
    ui.overlay.hidden = true;
    ui.status.textContent = "";
    lastTime = performance.now();
    syncHud();
    requestAnimationFrame(frame);
  }

  async function endGame() {
    running = false;
    syncHud();
    best = Math.max(best, game.score);
    ui.best.textContent = best;
    showOverlay("Fim de jogo", `Você fez ${game.score} pontos.`, "Jogar novamente");
    await saveScore(game.score);
    await loadLeaderboard();
  }

  // ---------- API ----------
  async function saveScore(score) {
    const player = ui.name.value.trim() || "Anônimo";
    try {
      const res = await fetch(SCORES_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ player, score }),
      });
      ui.status.textContent = res.ok
        ? "Pontuação salva no ranking!"
        : "Não foi possível salvar a pontuação.";
    } catch {
      ui.status.textContent = "Sem conexão com o servidor.";
    }
  }

  function renderBoard(lines) {
    ui.board.replaceChildren(
      ...lines.map((text) => {
        const li = document.createElement("li");
        li.textContent = text; // textContent evita injeção de HTML
        return li;
      })
    );
  }

  async function loadLeaderboard() {
    try {
      const res = await fetch(SCORES_URL, { headers: { Accept: "application/json" } });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const rows = await res.json();
      if (rows.length) {
        best = Math.max(best, rows[0].score);
        ui.best.textContent = best;
      }
      renderBoard(
        rows.length ? rows.map((r) => `${r.player} — ${r.score}`) : ["Ainda sem pontuações."]
      );
    } catch {
      renderBoard(["Não foi possível carregar o ranking."]);
    }
  }

  // ---------- controles ----------
  window.addEventListener("keydown", (e) => {
    if (document.activeElement === ui.name) return; // digitando o nome
    const k = e.key.length === 1 ? e.key.toLowerCase() : e.key;
    keys.add(k);
    if (running && (k === " " || k.startsWith("Arrow"))) e.preventDefault();
    if (running && k === " " && !e.repeat) fire();
  });

  window.addEventListener("keyup", (e) => {
    keys.delete(e.key.length === 1 ? e.key.toLowerCase() : e.key);
  });

  window.addEventListener("blur", () => keys.clear());
  ui.startBtn.addEventListener("click", start);

  // ---------- inicialização ----------
  draw(newGame(1, null));
  showOverlay(
    "Space Invaders",
    "Use ← → ou A/D para mover e ESPAÇO para atirar.",
    "Iniciar jogo"
  );
  loadLeaderboard();
})();
