from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import Dict, Any

app = FastAPI(title="Игровой Портал — Leaderboard & Admin Panel")

# Внутриигровая БД (в памяти)
users_db: Dict[str, str] = {}
stats_db: Dict[str, Dict[str, Any]] = {}


class AuthModel(BaseModel):
    username: str
    password: str


class RecordModel(BaseModel):
    username: str
    game: str
    score: int


class AdminActionModel(BaseModel):
    admin_name: str
    target_user: str
    add_wins: int


@app.post("/api/register")
async def register(data: AuthModel):
    if data.username in users_db:
        raise HTTPException(status_code=400, detail="Пользователь уже существует")
    users_db[data.username] = data.password
    stats_db[data.username] = {
        "total_wins": 0,
        "records": {"snake": 0, "pong": 0, "ttt": 0, "breakout": 0, "flappy": 0, "simon": 0, "space": 0, "g2048": 0,
                    "mines": 0, "racing": 0}
    }
    return {"message": "Успешная регистрация!"}


@app.post("/api/login")
async def login(data: AuthModel):
    if data.username not in users_db or users_db[data.username] != data.password:
        raise HTTPException(status_code=400, detail="Неверный логин или пароль")
    return {
        "message": "Успешный вход!",
        "username": data.username,
        "is_admin": data.username == "kirka",
        "stats": stats_db[data.username]
    }


@app.post("/api/save_score")
async def save_score(data: RecordModel):
    if data.username not in stats_db:
        return {"status": "guest"}
    user_stats = stats_db[data.username]
    current_rec = user_stats["records"].get(data.game, 0)

    if data.score > current_rec:
        user_stats["records"][data.game] = data.score
        user_stats["total_wins"] += 1  # Засчитываем за новый рекорд
    return {"status": "ok", "stats": user_stats}


@app.get("/api/leaderboard")
async def get_leaderboard():
    leaderboard = []
    for user, data in stats_db.items():
        leaderboard.append({
            "username": user,
            "total_wins": data["total_wins"],
            "records": data["records"]
        })
    leaderboard.sort(key=lambda x: x["total_wins"], reverse=True)
    return leaderboard[:10]


@app.post("/api/admin/give_wins")
async def admin_give_wins(data: AdminActionModel):
    if data.admin_name != "kirka":
        raise HTTPException(status_code=403, detail="Доступ запрещён! Только для kirka.")
    if data.target_user not in stats_db:
        raise HTTPException(status_code=444, detail="Игрок не найден")

    stats_db[data.target_user]["total_wins"] += data.add_wins
    return {"message": f"Выдано {data.add_wins} побед игроку {data.target_user}"}


HTML_CONTENT = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>Игровой Портал — Leaderboard & Admin</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: #0f172a; color: #f8fafc;
            display: flex; flex-direction: column; align-items: center;
            min-height: 100vh; padding: 20px;
        }

        .header {
            width: 100%; max-width: 900px;
            display: flex; justify-content: space-between; align-items: center;
            margin-bottom: 20px; background: #1e293b; padding: 15px 20px;
            border-radius: 12px; box-shadow: 0 4px 15px rgba(0,0,0,0.3);
        }
        h1 { font-size: 24px; color: #38bdf8; text-shadow: 0 0 10px rgba(56, 189, 248, 0.5); }
        .auth-box { display: flex; gap: 8px; align-items: center; }
        .auth-input {
            background: #0f172a; border: 1px solid #334155; color: #fff;
            padding: 6px 10px; border-radius: 6px; font-size: 13px; outline: none;
        }
        .auth-btn {
            background: #38bdf8; color: #0f172a; border: none;
            padding: 6px 12px; font-weight: bold; border-radius: 6px; cursor: pointer;
        }
        .user-profile { font-weight: bold; color: #22c55e; display: flex; gap: 15px; align-items: center; }

        .main-layout { display: flex; gap: 20px; width: 100%; max-width: 900px; justify-content: center; }

        .menu {
            display: flex; flex-wrap: wrap; justify-content: center;
            gap: 8px; margin-bottom: 20px; max-width: 900px;
        }
        .btn {
            background-color: #1e293b; color: #38bdf8; border: 2px solid #38bdf8;
            padding: 8px 14px; font-size: 14px; font-weight: bold; border-radius: 8px;
            cursor: pointer; transition: all 0.2s;
        }
        .btn:hover, .btn.active {
            background-color: #38bdf8; color: #0f172a; box-shadow: 0 0 15px rgba(56, 189, 248, 0.4);
        }

        .game-container {
            background-color: #1e293b; padding: 20px; border-radius: 12px;
            box-shadow: 0 10px 25px rgba(0, 0, 0, 0.5); display: flex;
            flex-direction: column; align-items: center;
        }

        /* Таблица лидеров Sidebar */
        .sidebar {
            width: 260px; background: #1e293b; padding: 15px;
            border-radius: 12px; box-shadow: 0 10px 25px rgba(0, 0, 0, 0.5);
            display: flex; flex-direction: column; gap: 10px;
        }
        .sidebar h2 { font-size: 16px; color: #facc15; border-bottom: 1px solid #334155; padding-bottom: 8px; }
        .lb-item { display: flex; justify-content: space-between; font-size: 13px; padding: 4px 0; border-bottom: 1px dashed #334155; }

        /* Админка для Kirka */
        .admin-panel {
            background: linear-gradient(135deg, #7c3aed, #db2777);
            padding: 15px; border-radius: 12px; margin-bottom: 20px;
            width: 100%; max-width: 900px; box-shadow: 0 0 20px rgba(219, 39, 119, 0.4);
        }
        .admin-panel h2 { color: #fff; font-size: 18px; margin-bottom: 10px; }

        canvas { background-color: #020617; border: 2px solid #334155; border-radius: 8px; display: block; }
        .grid-board { display: grid; grid-gap: 6px; background-color: #334155; padding: 6px; border-radius: 8px; }
        .grid-cell { display: flex; justify-content: center; align-items: center; font-weight: bold; cursor: pointer; color: #f8fafc; border-radius: 4px; }
        .ttt-cell { width: 90px; height: 90px; background-color: #020617; font-size: 40px; }
        .g2048-cell { width: 70px; height: 70px; background-color: #020617; font-size: 22px; }
        .mine-cell { width: 35px; height: 35px; background-color: #475569; font-size: 18px; }
        .mine-cell.open { background-color: #020617; }
        .simon-board { display: grid; grid-template-columns: repeat(2, 110px); grid-gap: 12px; }
        .simon-btn { width: 110px; height: 110px; border-radius: 12px; opacity: 0.6; cursor: pointer; }
        .simon-btn.active { opacity: 1; transform: scale(0.98); }
        #s-red { background: #ef4444; } #s-blue { background: #3b82f6; } #s-green { background: #22c55e; } #s-yellow { background: #eab308; }

        .hidden { display: none !important; }
        .score { margin-top: 15px; font-size: 18px; color: #94a3b8; text-align: center; }
        .controls-hint { margin-top: 10px; font-size: 14px; color: #64748b; text-align: center; }
    </style>
</head>
<body>

    <div class="header">
        <h1>🎮 Мега-Портал</h1>
        <div id="authContainer" class="auth-box">
            <input type="text" id="usernameInput" class="auth-input" placeholder="Логин">
            <input type="password" id="passwordInput" class="auth-input" placeholder="Пароль">
            <button class="auth-btn" onclick="userLogin()">Вход</button>
            <button class="auth-btn" style="background:#a855f7; color:#fff;" onclick="userRegister()">Регистрация</button>
        </div>
        <div id="userProfile" class="user-profile hidden">
            <span id="profName"></span>
            <span style="color: #facc15;">🏆 Побед: <span id="profWins">0</span></span>
        </div>
    </div>

    <!-- Панель Администратора KIRKA -->
    <div id="adminPanel" class="admin-panel hidden">
        <h2>👑 Панель Создателя (Kirka Admin)</h2>
        <div style="display: flex; gap: 10px; align-items: center;">
            <input type="text" id="targetUserInput" class="auth-input" placeholder="Никнейм игрока">
            <input type="number" id="winsAmountInput" class="auth-input" value="100" style="width: 80px;">
            <button class="auth-btn" style="background: #22c55e; color:#fff;" onclick="adminAddWins()">Выдать победы</button>
        </div>
    </div>

    <div class="menu">
        <button class="btn active" onclick="switchGame('snake')">🐍 Змейка</button>
        <button class="btn" onclick="switchGame('pong')">🏓 Пинг-Понг</button>
        <button class="btn" onclick="switchGame('ttt')">❌⭕ Крестики</button>
        <button class="btn" onclick="switchGame('breakout')">🧱 Арканоид</button>
        <button class="btn" onclick="switchGame('flappy')">🐥 Flappy Bird</button>
        <button class="btn" onclick="switchGame('simon')">🧠 Симон</button>
        <button class="btn" onclick="switchGame('space')">🚀 Космос</button>
        <button class="btn" onclick="switchGame('g2048')">🕹️ 2048</button>
        <button class="btn" onclick="switchGame('mines')">💣 Сапёр</button>
        <button class="btn" onclick="switchGame('racing')">🏎️ Гонки</button>
    </div>

    <div class="main-layout">
        <div class="game-container">
            <!-- 1. Змейка -->
            <div id="snake-game">
                <canvas id="snakeCanvas" width="400" height="400"></canvas>
                <div class="score">Счёт: <span id="snakeScore">0</span></div>
                <div class="controls-hint">Управление: Стрелочки клавиатуры</div>
            </div>

            <!-- 2. Пинг-Понг -->
            <div id="pong-game" class="hidden">
                <canvas id="pongCanvas" width="500" height="300"></canvas>
                <div class="score">Вы: <span id="pongPlayer">0</span> | Бот: <span id="pongBot">0</span></div>
                <div class="controls-hint">Управление: Мышь вверх/вниз</div>
            </div>

            <!-- 3. Крестики -->
            <div id="ttt-game" class="hidden">
                <div class="grid-board" id="tttBoard" style="grid-template-columns: repeat(3, 90px);"></div>
                <div class="score" id="tttStatus">Ход X</div>
                <button class="btn" style="margin-top: 15px;" onclick="resetTTT()">Заново</button>
            </div>

            <!-- 4. Арканоид -->
            <div id="breakout-game" class="hidden">
                <canvas id="breakoutCanvas" width="480" height="340"></canvas>
                <div class="score">Счёт: <span id="breakoutScore">0</span> | Уровень: <span id="breakoutLvl">1</span></div>
                <div class="controls-hint">Генерация блоков случайная</div>
            </div>

            <!-- 5. Flappy Bird -->
            <div id="flappy-game" class="hidden">
                <canvas id="flappyCanvas" width="360" height="440"></canvas>
                <div class="score">Счёт: <span id="flappyScore">0</span></div>
                <div class="controls-hint">Управление: Пробел или Клик мышью</div>
            </div>

            <!-- 6. Симон -->
            <div id="simon-game" class="hidden" style="text-align: center;">
                <div class="simon-board">
                    <div class="simon-btn" id="s-red" onclick="simonClick(0)"></div>
                    <div class="simon-btn" id="s-blue" onclick="simonClick(1)"></div>
                    <div class="simon-btn" id="s-green" onclick="simonClick(2)"></div>
                    <div class="simon-btn" id="s-yellow" onclick="simonClick(3)"></div>
                </div>
                <div class="score">Уровень: <span id="simonScore">0</span></div>
                <button class="btn" style="margin-top: 15px;" onclick="startSimon()">Старт</button>
            </div>

            <!-- 7. КОСМОС -->
            <div id="space-game" class="hidden">
                <canvas id="spaceCanvas" width="460" height="400"></canvas>
                <div class="score">Счёт: <span id="spaceScore">0</span> | Жизни: <span id="spaceLives">❤️❤️❤️</span></div>
                <div class="controls-hint">Бонусы: 🛡️ Щит, ⚡ Скорострельность, ❤️ Жизнь!</div>
            </div>

            <!-- 8. 2048 -->
            <div id="g2048-game" class="hidden" style="text-align: center;">
                <div class="grid-board" id="g2048Board" style="grid-template-columns: repeat(4, 70px);"></div>
                <div class="score">Счёт: <span id="g2048Score">0</span></div>
                <div class="controls-hint">Управление: Стрелочки клавиатуры</div>
                <button class="btn" style="margin-top: 10px;" onclick="start2048()">Новая игра</button>
            </div>

            <!-- 9. Сапёр -->
            <div id="mines-game" class="hidden" style="text-align: center;">
                <div class="grid-board" id="minesBoard" style="grid-template-columns: repeat(8, 35px);"></div>
                <div class="score" id="minesStatus">Мины: 10</div>
                <div class="controls-hint">ЛКМ — Открыть, ПКМ — Флаг</div>
                <button class="btn" style="margin-top: 10px;" onclick="startMines()">Сброс</button>
            </div>

            <!-- 10. Гонки -->
            <div id="racing-game" class="hidden">
                <canvas id="racingCanvas" width="360" height="450"></canvas>
                <div class="score">Счёт: <span id="racingScore">0</span> | Скорость: <span id="racingSpeed">1.0</span>x</div>
                <div class="controls-hint">Собирай монетки и объезжай препятствия</div>
            </div>
        </div>

        <!-- Боковая панель Таблицы Лидеров -->
        <div class="sidebar">
            <h2>🏆 Топ Игроков (Победы)</h2>
            <div id="leaderboardList">Загрузка...</div>
        </div>
    </div>

    <script>
        let currentGame = 'snake';
        let animId = null, gameInterval = null;
        let currentUser = null, userTotalWins = 0;

        // AUTH & API
        async function userRegister() {
            const u = document.getElementById('usernameInput').value;
            const p = document.getElementById('passwordInput').value;
            if(!u || !p) return alert('Заполните поля!');
            const res = await fetch('/api/register', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({username: u, password: p}) });
            const d = await res.json();
            if(res.ok) alert('Зарегистрирован! Войдите.'); else alert(d.detail);
        }

        async function userLogin() {
            const u = document.getElementById('usernameInput').value;
            const p = document.getElementById('passwordInput').value;
            if(!u || !p) return alert('Заполните поля!');
            const res = await fetch('/api/login', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({username: u, password: p}) });
            const d = await res.json();
            if(res.ok) {
                currentUser = d.username;
                userTotalWins = d.stats.total_wins;
                document.getElementById('authContainer').classList.add('hidden');
                document.getElementById('userProfile').classList.remove('hidden');
                document.getElementById('profName').innerText = '👤 ' + currentUser;
                document.getElementById('profWins').innerText = userTotalWins;

                // Включаем Админку если никнейм kirka
                if (d.is_admin) {
                    document.getElementById('adminPanel').classList.remove('hidden');
                }
                updateLeaderboard();
            } else alert(d.detail);
        }

        async function saveScoreAPI(game, score) {
            if (!currentUser) return;
            const res = await fetch('/api/save_score', {
                method: 'POST', headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({username: currentUser, game: game, score: score})
            });
            const d = await res.json();
            if (d.stats) {
                userTotalWins = d.stats.total_wins;
                document.getElementById('profWins').innerText = userTotalWins;
                updateLeaderboard();
            }
        }

        async function updateLeaderboard() {
            const res = await fetch('/api/leaderboard');
            const data = await res.json();
            const list = document.getElementById('leaderboardList');
            list.innerHTML = '';
            if (data.length === 0) { list.innerHTML = '<div class="lb-item">Игроков пока нет</div>'; return; }
            data.forEach((item, index) => {
                let crown = index === 0 ? '🥇 ' : (index === 1 ? '🥈 ' : (index === 2 ? '🥉 ' : ''));
                list.innerHTML += `<div class="lb-item"><span>${crown}${item.username}</span><b>${item.total_wins} W</b></div>`;
            });
        }
        updateLeaderboard();

        async function adminAddWins() {
            const target = document.getElementById('targetUserInput').value;
            const amount = parseInt(document.getElementById('winsAmountInput').value);
            if (!target) return alert('Введите никнейм!');
            const res = await fetch('/api/admin/give_wins', {
                method: 'POST', headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({admin_name: currentUser, target_user: target, add_wins: amount})
            });
            const d = await res.json();
            alert(d.message || d.detail);
            updateLeaderboard();
        }

        function stopAllLoop() { if (animId) cancelAnimationFrame(animId); if (gameInterval) clearInterval(gameInterval); }

        function switchGame(game) {
            currentGame = game; stopAllLoop();
            document.querySelectorAll('.menu .btn').forEach(b => b.classList.remove('active'));
            event.target.classList.add('active');

            ['snake', 'pong', 'ttt', 'breakout', 'flappy', 'simon', 'space', 'g2048', 'mines', 'racing'].forEach(g => {
                document.getElementById(g + '-game').classList.add('hidden');
            });

            if (game === 'snake') { document.getElementById('snake-game').classList.remove('hidden'); startSnake(); }
            else if (game === 'pong') { document.getElementById('pong-game').classList.remove('hidden'); startPong(); }
            else if (game === 'ttt') { document.getElementById('ttt-game').classList.remove('hidden'); resetTTT(); }
            else if (game === 'breakout') { document.getElementById('breakout-game').classList.remove('hidden'); startBreakout(); }
            else if (game === 'flappy') { document.getElementById('flappy-game').classList.remove('hidden'); startFlappy(); }
            else if (game === 'simon') { document.getElementById('simon-game').classList.remove('hidden'); }
            else if (game === 'space') { document.getElementById('space-game').classList.remove('hidden'); startSpace(); }
            else if (game === 'g2048') { document.getElementById('g2048-game').classList.remove('hidden'); start2048(); }
            else if (game === 'mines') { document.getElementById('mines-game').classList.remove('hidden'); startMines(); }
            else if (game === 'racing') { document.getElementById('racing-game').classList.remove('hidden'); startRacing(); }
        }

        // 1. Змейка
        function startSnake() {
            const canvas = document.getElementById('snakeCanvas'), ctx = canvas.getContext('2d'), grid = 20;
            let score = 0, snake = { x: 160, y: 160, dx: grid, dy: 0, cells: [], maxCells: 4 }, apple = { x: 320, y: 320 };
            document.getElementById('snakeScore').innerText = score;
            document.onkeydown = e => {
                if (e.which === 37 && snake.dx === 0) { snake.dx = -grid; snake.dy = 0; }
                else if (e.which === 38 && snake.dy === 0) { snake.dy = -grid; snake.dx = 0; }
                else if (e.which === 39 && snake.dx === 0) { snake.dx = grid; snake.dy = 0; }
                else if (e.which === 40 && snake.dy === 0) { snake.dy = grid; snake.dx = 0; }
            };
            gameInterval = setInterval(() => {
                ctx.clearRect(0, 0, canvas.width, canvas.height);
                snake.x += snake.dx; snake.y += snake.dy;
                if (snake.x < 0) snake.x = canvas.width - grid; else if (snake.x >= canvas.width) snake.x = 0;
                if (snake.y < 0) snake.y = canvas.height - grid; else if (snake.y >= canvas.height) snake.y = 0;
                snake.cells.unshift({x: snake.x, y: snake.y});
                if (snake.cells.length > snake.maxCells) snake.cells.pop();
                ctx.fillStyle = '#ef4444'; ctx.fillRect(apple.x, apple.y, grid-1, grid-1);
                ctx.fillStyle = '#22c55e';
                snake.cells.forEach((cell, index) => {
                    ctx.fillRect(cell.x, cell.y, grid-1, grid-1);
                    if (cell.x === apple.x && cell.y === apple.y) {
                        snake.maxCells++; score += 10; document.getElementById('snakeScore').innerText = score;
                        saveScoreAPI('snake', score);
                        apple.x = Math.floor(Math.random() * (canvas.width / grid)) * grid;
                        apple.y = Math.floor(Math.random() * (canvas.height / grid)) * grid;
                    }
                    for (let i = index + 1; i < snake.cells.length; i++) {
                        if (cell.x === snake.cells[i].x && cell.y === snake.cells[i].y) {
                            snake.x = 160; snake.y = 160; snake.cells = []; snake.maxCells = 4;
                            snake.dx = grid; snake.dy = 0; score = 0; document.getElementById('snakeScore').innerText = score;
                        }
                    }
                });
            }, 100);
        }

        // 2. Пинг-Понг
        function startPong() {
            const canvas = document.getElementById('pongCanvas'), ctx = canvas.getContext('2d');
            let playerY = 110, botY = 110, ballX = 250, ballY = 150, ballDX = 3.5, ballDY = 3.5, playerScore = 0, botScore = 0;
            canvas.onmousemove = e => { playerY = e.clientY - canvas.getBoundingClientRect().top - 40; };
            gameInterval = setInterval(() => {
                ballX += ballDX; ballY += ballDY; botY += (ballY - (botY + 40)) * 0.045;
                if (ballY <= 0 || ballY >= canvas.height) ballDY *= -1;
                if (ballX <= 15 && ballY >= playerY && ballY <= playerY + 80) ballDX *= -1;
                if (ballX >= canvas.width - 15 && ballY >= botY && ballY <= botY + 80) ballDX *= -1;
                if (ballX < 0) { botScore++; reset(); }
                if (ballX > canvas.width) { playerScore++; saveScoreAPI('pong', playerScore); reset(); }
                document.getElementById('pongPlayer').innerText = playerScore; document.getElementById('pongBot').innerText = botScore;
                ctx.clearRect(0, 0, canvas.width, canvas.height);
                ctx.fillStyle = '#38bdf8'; ctx.fillRect(5, playerY, 10, 80);
                ctx.fillStyle = '#f43f5e'; ctx.fillRect(canvas.width - 15, botY, 10, 80);
                ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(ballX, ballY, 8, 0, Math.PI*2); ctx.fill();
            }, 1000/60);
            function reset() { ballX = canvas.width/2; ballY = canvas.height/2; ballDX = (Math.random() > 0.5 ? 1 : -1) * 3.5; }
        }

        // 3. Крестики
        let tttBoard = Array(9).fill(null), tttTurn = 'X';
        function resetTTT() { tttBoard = Array(9).fill(null); tttTurn = 'X'; document.getElementById('tttStatus').innerText = 'Ход X'; renderTTT(); }
        function renderTTT() {
            const b = document.getElementById('tttBoard'); b.innerHTML = '';
            tttBoard.forEach((val, i) => {
                const cell = document.createElement('div'); cell.className = 'grid-cell ttt-cell'; cell.innerText = val || '';
                cell.onclick = () => {
                    if (tttBoard[i] || checkTTT()) return;
                    tttBoard[i] = tttTurn;
                    if (checkTTT()) {
                        document.getElementById('tttStatus').innerText = `Победа: ${tttTurn}! 🎉`;
                        if (tttTurn === 'X') saveScoreAPI('ttt', 1);
                    }
                    else if (tttBoard.every(c => c)) document.getElementById('tttStatus').innerText = 'Ничья! 🤝';
                    else { tttTurn = tttTurn === 'X' ? 'O' : 'X'; document.getElementById('tttStatus').innerText = `Ход ${tttTurn}`; }
                    renderTTT();
                };
                b.appendChild(cell);
            });
        }
        function checkTTT() {
            const wins = [[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]];
            return wins.some(([a,b,c]) => tttBoard[a] && tttBoard[a] === tttBoard[b] && tttBoard[a] === tttBoard[c]);
        }

        // 4. Арканоид
        function startBreakout() {
            const canvas = document.getElementById('breakoutCanvas'), ctx = canvas.getContext('2d');
            let paddleX = (canvas.width - 75)/2, x = canvas.width/2, y = canvas.height - 30;
            let level = 1, score = 0, dx = 3, dy = -3;
            const w = 70, h = 18, pad = 8, offT = 30, offL = 10;
            let bricks = [];
            const colorPalette = ['#38bdf8', '#ec4899', '#22c55e', '#eab308', '#a855f7'];

            function buildRandomLevel() {
                bricks = [];
                let cols = 6, rows = 4 + Math.floor(Math.random() * 2);
                for(let c=0; c<cols; c++) {
                    bricks[c] = [];
                    for(let r=0; r<rows; r++) {
                        if (Math.random() < 0.2) bricks[c][r] = { status: 0 };
                        else bricks[c][r] = { status: Math.random() < 0.3 ? 2 : 1, color: colorPalette[Math.floor(Math.random() * colorPalette.length)] };
                    }
                }
            }
            buildRandomLevel();
            canvas.onmousemove = e => { let relX = e.clientX - canvas.getBoundingClientRect().left; if (relX > 0 && relX < canvas.width) paddleX = relX - 37.5; };

            function loop() {
                if (currentGame !== 'breakout') return;
                ctx.clearRect(0, 0, canvas.width, canvas.height);
                let remainingBricks = 0;
                for(let c=0; c<bricks.length; c++) {
                    for(let r=0; r<bricks[c].length; r++) {
                        let b = bricks[c][r];
                        if (b.status > 0) {
                            remainingBricks++;
                            let bx = c*(w+pad)+offL, by = r*(h+pad)+offT;
                            ctx.fillStyle = b.status === 2 ? '#f43f5e' : b.color;
                            ctx.fillRect(bx, by, w, h);
                            if (x > bx && x < bx+w && y > by && y < by+h) {
                                dy = -dy; b.status--; score += 10;
                                document.getElementById('breakoutScore').innerText = score;
                                saveScoreAPI('breakout', score);
                            }
                        }
                    }
                }
                if (remainingBricks === 0) { level++; document.getElementById('breakoutLvl').innerText = level; buildRandomLevel(); x = canvas.width/2; y = canvas.height-30; dx = (dx > 0 ? 1 : -1) * (3 + level * 0.3); dy = -(3 + level * 0.3); }
                if (x + dx > canvas.width - 7 || x + dx < 7) dx = -dx;
                if (y + dy < 7) dy = -dy;
                else if (y + dy > canvas.height - 15) {
                    if (x > paddleX && x < paddleX + 75) dy = -dy;
                    else { x = canvas.width/2; y = canvas.height-30; dx = 3; dy = -3; level = 1; score = 0; document.getElementById('breakoutScore').innerText = score; document.getElementById('breakoutLvl').innerText = level; buildRandomLevel(); }
                }
                x += dx; y += dy;
                ctx.fillStyle = "#eab308"; ctx.beginPath(); ctx.arc(x, y, 7, 0, Math.PI*2); ctx.fill();
                ctx.fillStyle = "#22c55e"; ctx.fillRect(paddleX, canvas.height - 12, 75, 10);
                animId = requestAnimationFrame(loop);
            }
            loop();
        }

        // 5. Flappy Bird
        function startFlappy() {
            const canvas = document.getElementById('flappyCanvas'), ctx = canvas.getContext('2d');
            let birdY = 200, velocity = 0, gravity = 0.35, score = 0, pipes = [];
            let clouds = [{x: 50, y: 50}, {x: 200, y: 100}, {x: 300, y: 30}];
            function jump() { velocity = -6; }
            document.onkeydown = e => { if (e.code === 'Space' && currentGame === 'flappy') jump(); };
            canvas.onclick = jump;
            gameInterval = setInterval(() => {
                velocity += gravity; birdY += velocity;
                let skyGradient = ctx.createLinearGradient(0, 0, 0, canvas.height);
                skyGradient.addColorStop(0, '#38bdf8'); skyGradient.addColorStop(0.8, '#bae6fd'); skyGradient.addColorStop(1, '#86efac');
                ctx.fillStyle = skyGradient; ctx.fillRect(0, 0, canvas.width, canvas.height);
                ctx.fillStyle = 'rgba(255, 255, 255, 0.7)';
                clouds.forEach(c => {
                    c.x -= 0.5; if(c.x < -60) c.x = canvas.width + 20;
                    ctx.beginPath(); ctx.arc(c.x, c.y, 18, 0, Math.PI*2); ctx.arc(c.x+15, c.y-8, 14, 0, Math.PI*2); ctx.arc(c.x+30, c.y, 18, 0, Math.PI*2); ctx.fill();
                });
                if (pipes.length === 0 || pipes[pipes.length - 1].x < canvas.width - 160) {
                    let topH = Math.random() * (canvas.height - 220) + 40;
                    pipes.push({ x: canvas.width, top: topH, passed: false });
                }
                pipes.forEach(p => {
                    p.x -= 2; let pWidth = 50;
                    let pipeGrad = ctx.createLinearGradient(p.x, 0, p.x + pWidth, 0);
                    pipeGrad.addColorStop(0, '#15803d'); pipeGrad.addColorStop(0.5, '#4ade80'); pipeGrad.addColorStop(1, '#166534');
                    ctx.fillStyle = pipeGrad;
                    ctx.fillRect(p.x, 0, pWidth, p.top); ctx.fillRect(p.x - 3, p.top - 15, pWidth + 6, 15);
                    ctx.fillRect(p.x, p.top + 110, pWidth, canvas.height); ctx.fillRect(p.x - 3, p.top + 110, pWidth + 6, 15);
                    if (!p.passed && p.x < 80) { score++; p.passed = true; document.getElementById('flappyScore').innerText = score; saveScoreAPI('flappy', score); }
                    if ((80 > p.x - 10 && 80 < p.x + pWidth + 10) && (birdY - 10 < p.top || birdY + 10 > p.top + 110)) { birdY = 200; velocity = 0; pipes = []; score = 0; document.getElementById('flappyScore').innerText = score; }
                });
                if (birdY > canvas.height - 20 || birdY < 0) { birdY = 200; velocity = 0; pipes = []; score = 0; }
                ctx.save(); ctx.translate(80, birdY); ctx.rotate(Math.min(Math.PI/4, Math.max(-Math.PI/4, velocity * 0.08)));
                ctx.fillStyle = '#facc15'; ctx.beginPath(); ctx.arc(0, 0, 14, 0, Math.PI*2); ctx.fill();
                ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(6, -4, 5, 0, Math.PI*2); ctx.fill();
                ctx.fillStyle = '#000'; ctx.beginPath(); ctx.arc(7, -4, 2, 0, Math.PI*2); ctx.fill();
                ctx.fillStyle = '#f97316'; ctx.beginPath(); ctx.moveTo(10, 0); ctx.lineTo(18, 4); ctx.lineTo(10, 8); ctx.closePath(); ctx.fill();
                ctx.restore();
            }, 1000/60);
        }

        // 6. Симон
        let simonSeq = [], simonUserSeq = [], simonLevel = 0, colors = ['s-red', 's-blue', 's-green', 's-yellow'];
        function startSimon() { simonSeq = []; simonLevel = 0; nextSimon(); }
        function nextSimon() {
            simonUserSeq = []; simonLevel++; document.getElementById('simonScore').innerText = simonLevel;
            saveScoreAPI('simon', simonLevel);
            simonSeq.push(Math.floor(Math.random() * 4));
            let i = 0, interval = setInterval(() => { flashSimon(simonSeq[i]); i++; if (i >= simonSeq.length) clearInterval(interval); }, 700);
        }
        function flashSimon(idx) { let el = document.getElementById(colors[idx]); el.classList.add('active'); setTimeout(() => el.classList.remove('active'), 350); }
        function simonClick(idx) {
            flashSimon(idx); simonUserSeq.push(idx);
            let cur = simonUserSeq.length - 1;
            if (simonUserSeq[cur] !== simonSeq[cur]) { alert('Ошибка!'); startSimon(); return; }
            if (simonUserSeq.length === simonSeq.length) setTimeout(nextSimon, 800);
        }

        // 7. КОСМОС
        function startSpace() {
            const canvas = document.getElementById('spaceCanvas'), ctx = canvas.getContext('2d');
            let playerX = canvas.width/2 - 18, bullets = [], enemyBullets = [], aliens = [], powerups = [];
            let score = 0, wave = 1, lives = 3, moveRight = true;
            let shieldTime = 0, rapidTime = 0;
            let stars = Array(40).fill(0).map(() => ({ x: Math.random()*canvas.width, y: Math.random()*canvas.height, size: Math.random()*2+1 }));

            function updateLivesDisplay() { document.getElementById('spaceLives').innerText = '❤️'.repeat(lives) || '💀'; }
            function spawnAliens() {
                aliens = [];
                for(let r=0; r<3; r++) {
                    for(let c=0; c<7; c++) {
                        let type = r === 0 ? 'heavy' : (r === 1 ? 'medium' : 'light');
                        let hp = type === 'heavy' ? 3 : (type === 'medium' ? 2 : 1);
                        let color = type === 'heavy' ? '#a855f7' : (type === 'medium' ? '#eab308' : '#22c55e');
                        aliens.push({ x: c*55 + 40, y: r*30 + 30, type: type, hp: hp, maxHp: hp, color: color, alive: true });
                    }
                }
            }
            spawnAliens(); updateLivesDisplay();

            document.onkeydown = e => {
                if (currentGame !== 'space') return;
                if (e.code === 'ArrowLeft' && playerX > 0) playerX -= 20;
                if (e.code === 'ArrowRight' && playerX < canvas.width - 36) playerX += 20;
                if (e.code === 'Space') {
                    let maxB = rapidTime > 0 ? 8 : 3;
                    if (bullets.length < maxB) bullets.push({x: playerX + 16, y: canvas.height - 30});
                }
            };

            function gameLoop() {
                if (currentGame !== 'space') return;
                ctx.clearRect(0, 0, canvas.width, canvas.height);
                ctx.fillStyle = '#fff';
                stars.forEach(s => { s.y += 0.5; if(s.y > canvas.height) s.y = 0; ctx.fillRect(s.x, s.y, s.size, s.size); });

                if (shieldTime > 0) shieldTime--;
                if (rapidTime > 0) rapidTime--;

                ctx.fillStyle = '#38bdf8';
                ctx.fillRect(playerX, canvas.height - 20, 36, 14);
                ctx.fillRect(playerX + 14, canvas.height - 26, 8, 6);

                if (shieldTime > 0) {
                    ctx.strokeStyle = '#00fff5'; ctx.lineWidth = 3;
                    ctx.beginPath(); ctx.arc(playerX + 18, canvas.height - 13, 26, 0, Math.PI*2); ctx.stroke();
                }

                ctx.fillStyle = rapidTime > 0 ? '#f43f5e' : '#38bdf8';
                for (let bi = bullets.length - 1; bi >= 0; bi--) {
                    let b = bullets[bi]; b.y -= 8; ctx.fillRect(b.x, b.y, 4, 12);
                    if (b.y < 0) { bullets.splice(bi, 1); continue; }
                    for (let a of aliens) {
                        if (a.alive && b.x > a.x && b.x < a.x + 32 && b.y > a.y && b.y < a.y + 22) {
                            a.hp--; bullets.splice(bi, 1);
                            if (a.hp <= 0) {
                                a.alive = false; score += a.maxHp * 15;
                                document.getElementById('spaceScore').innerText = score;
                                saveScoreAPI('space', score);
                                if (Math.random() < 0.25) {
                                    let pType = Math.random() < 0.4 ? 'shield' : (Math.random() < 0.7 ? 'rapid' : 'life');
                                    powerups.push({ x: a.x + 10, y: a.y, type: pType });
                                }
                            }
                            break;
                        }
                    }
                }

                powerups.forEach((p, pi) => {
                    p.y += 2;
                    let icon = p.type === 'shield' ? '🛡️' : (p.type === 'rapid' ? '⚡' : '❤️');
                    ctx.font = '16px sans-serif'; ctx.fillText(icon, p.x, p.y);
                    if (p.x > playerX - 10 && p.x < playerX + 40 && p.y > canvas.height - 30) {
                        if (p.type === 'shield') shieldTime = 300;
                        else if (p.type === 'rapid') rapidTime = 300;
                        else if (p.type === 'life') { lives = Math.min(5, lives + 1); updateLivesDisplay(); }
                        powerups.splice(pi, 1);
                    } else if (p.y > canvas.height) powerups.splice(pi, 1);
                });

                for (let ebi = enemyBullets.length - 1; ebi >= 0; ebi--) {
                    let eb = enemyBullets[ebi]; eb.y += eb.speed;
                    ctx.fillStyle = eb.color; ctx.fillRect(eb.x, eb.y, eb.size, eb.size * 2);
                    if (eb.y > canvas.height) { enemyBullets.splice(ebi, 1); continue; }

                    if (shieldTime === 0 && eb.x > playerX - 2 && eb.x < playerX + 38 && eb.y > canvas.height - 22) {
                        enemyBullets.splice(ebi, 1); lives--; updateLivesDisplay();
                        if (lives <= 0) {
                            alert('Корабль уничтожен!'); lives = 3; wave = 1; score = 0; shieldTime = 0;
                            document.getElementById('spaceScore').innerText = score; updateLivesDisplay();
                            spawnAliens(); enemyBullets = []; bullets = []; powerups = [];
                        }
                        break;
                    }
                }

                let edgeHit = false, aliveCount = 0;
                aliens.forEach(a => {
                    if (!a.alive) return;
                    aliveCount++; ctx.fillStyle = a.color; ctx.fillRect(a.x, a.y, 32, 22);
                    if (a.maxHp > 1) { ctx.fillStyle = '#fff'; ctx.fillRect(a.x, a.y - 4, (a.hp/a.maxHp)*32, 2); }
                    a.x += moveRight ? (0.8 + wave * 0.2) : -(0.8 + wave * 0.2);
                    if (a.x > canvas.width - 40 || a.x < 10) edgeHit = true;
                    if (Math.random() < 0.0025 * wave && enemyBullets.length < 5) {
                        let bSpeed = a.type === 'light' ? 5 : (a.type === 'medium' ? 3.5 : 2.5);
                        let bSize = a.type === 'heavy' ? 6 : 3;
                        enemyBullets.push({ x: a.x + 14, y: a.y + 22, speed: bSpeed, size: bSize, color: a.color });
                    }
                });

                if (edgeHit) { moveRight = !moveRight; aliens.forEach(a => a.y += 10); }
                if (aliveCount === 0) { wave++; spawnAliens(); }
                animId = requestAnimationFrame(gameLoop);
            }
            gameLoop();
        }

        // 8. 2048
        let board2048 = [], score2048 = 0;
        function start2048() { board2048 = Array(16).fill(0); score2048 = 0; addTile2048(); addTile2048(); render2048(); }
        function addTile2048() {
            let empty = board2048.map((v, i) => v === 0 ? i : null).filter(v => v !== null);
            if (empty.length) board2048[empty[Math.floor(Math.random()*empty.length)]] = Math.random() < 0.9 ? 2 : 4;
        }
        function render2048() {
            const b = document.getElementById('g2048Board'); b.innerHTML = '';
            document.getElementById('g2048Score').innerText = score2048;
            saveScoreAPI('g2048', score2048);
            board2048.forEach(val => {
                const cell = document.createElement('div'); cell.className = 'grid-cell g2048-cell';
                cell.innerText = val ? val : '';
                if(val) cell.style.backgroundColor = val === 2 ? '#334155' : val === 4 ? '#475569' : val === 8 ? '#f97316' : '#eab308';
                b.appendChild(cell);
            });
        }
        document.addEventListener('keydown', e => {
            if (currentGame !== 'g2048') return;
            let prev = [...board2048];
            if (e.key === 'ArrowLeft') slide2048(0, 1, 2, 3);
            if (e.key === 'ArrowRight') slide2048(3, 2, 1, 0);
            if (e.key === 'ArrowUp') slide2048(0, 4, 8, 12);
            if (e.key === 'ArrowDown') slide2048(12, 8, 4, 0);
            if (JSON.stringify(prev) !== JSON.stringify(board2048)) { addTile2048(); render2048(); }
        });
        function slide2048(...indices) {
            for (let i = 0; i < 4; i++) {
                let row = indices.map(idx => board2048[idx + (indices[0] % 4 === 0 && indices[1] - indices[0] === 1 ? i*4 : i)]);
                let filtered = row.filter(x => x);
                for (let j = 0; j < filtered.length - 1; j++) {
                    if (filtered[j] === filtered[j+1]) { filtered[j] *= 2; score2048 += filtered[j]; filtered[j+1] = 0; }
                }
                filtered = filtered.filter(x => x);
                while (filtered.length < 4) filtered.push(0);
                filtered.forEach((val, j) => { board2048[indices[j] + (indices[0] % 4 === 0 && indices[1] - indices[0] === 1 ? i*4 : i)] = val; });
            }
        }

        // 9. Сапёр
        let minesBoard = [];
        function startMines() {
            minesBoard = Array(64).fill(0).map(() => ({ mine: false, open: false, flag: false, count: 0 }));
            let placed = 0;
            while(placed < 10) {
                let r = Math.floor(Math.random()*64);
                if (!minesBoard[r].mine) { minesBoard[r].mine = true; placed++; }
            }
            renderMines();
        }
        function renderMines() {
            const b = document.getElementById('minesBoard'); b.innerHTML = '';
            minesBoard.forEach((cell, i) => {
                const el = document.createElement('div');
                el.className = 'grid-cell mine-cell' + (cell.open ? ' open' : '');
                el.innerText = cell.flag ? '🚩' : cell.open ? (cell.mine ? '💣' : cell.count || '') : '';
                el.onclick = () => openMine(i);
                el.oncontextmenu = (e) => { e.preventDefault(); cell.flag = !cell.flag; renderMines(); };
                b.appendChild(el);
            });
        }
        function openMine(i) {
            if (minesBoard[i].open || minesBoard[i].flag) return;
            minesBoard[i].open = true;
            if (minesBoard[i].mine) { alert('Бум! Игра окончена.'); startMines(); return; }
            saveScoreAPI('mines', 10);
            renderMines();
        }

        // 10. Гонки
        function startRacing() {
            const canvas = document.getElementById('racingCanvas'), ctx = canvas.getContext('2d');
            const lanes = [70, 180, 290];
            let currentLane = 1, playerY = 360, obstacles = [], coins = [], score = 0, speed = 4, frame = 0;

            document.onkeydown = e => {
                if (currentGame !== 'racing') return;
                if (e.code === 'ArrowLeft' && currentLane > 0) currentLane--;
                if (e.code === 'ArrowRight' && currentLane < 2) currentLane++;
            };

            function gameLoop() {
                if (currentGame !== 'racing') return;
                frame++; ctx.clearRect(0, 0, canvas.width, canvas.height);
                ctx.fillStyle = '#16a34a'; ctx.fillRect(0, 0, 30, canvas.height); ctx.fillRect(canvas.width - 30, 0, 30, canvas.height);
                ctx.fillStyle = '#334155'; ctx.fillRect(30, 0, 300, canvas.height);
                ctx.strokeStyle = '#f8fafc'; ctx.lineWidth = 4; ctx.setLineDash([20, 20]); ctx.lineDashOffset = -frame * speed;
                ctx.beginPath(); ctx.moveTo(125, 0); ctx.lineTo(125, canvas.height); ctx.stroke();
                ctx.beginPath(); ctx.moveTo(235, 0); ctx.lineTo(235, canvas.height); ctx.stroke();
                ctx.setLineDash([]);

                if (frame % 300 === 0) { speed += 0.4; document.getElementById('racingSpeed').innerText = (speed/4).toFixed(1); }

                if (frame % 55 === 0) {
                    let availableLanes = [0, 1, 2];
                    let obstacleCount = Math.random() < 0.7 ? 1 : 2;
                    for (let i = 0; i < obstacleCount; i++) {
                        let randIndex = Math.floor(Math.random() * availableLanes.length);
                        let chosenLane = availableLanes.splice(randIndex, 1)[0];
                        obstacles.push({ lane: chosenLane, y: -60, color: Math.random() > 0.5 ? '#ef4444' : '#eab308' });
                    }
                    if (availableLanes.length > 0 && Math.random() < 0.5) coins.push({ lane: availableLanes[0], y: -40 });
                }

                for (let ci = coins.length - 1; ci >= 0; ci--) {
                    let c = coins[ci]; c.y += speed;
                    let coinX = lanes[c.lane];
                    ctx.fillStyle = '#facc15'; ctx.beginPath(); ctx.arc(coinX, c.y, 10, 0, Math.PI*2); ctx.fill();
                    ctx.fillStyle = '#854d0e'; ctx.font = '12px bold sans-serif'; ctx.fillText('$', coinX - 3, c.y + 4);
                    if (c.lane === currentLane && Math.abs(c.y - playerY) < 30) {
                        coins.splice(ci, 1); score += 50;
                        document.getElementById('racingScore').innerText = score;
                        saveScoreAPI('racing', score);
                    }
                    else if (c.y > canvas.height) coins.splice(ci, 1);
                }

                for (let oi = obstacles.length - 1; oi >= 0; oi--) {
                    let o = obstacles[oi]; o.y += speed;
                    let obsX = lanes[o.lane] - 20;
                    ctx.fillStyle = o.color; ctx.fillRect(obsX, o.y, 40, 55);
                    ctx.fillStyle = '#000'; ctx.fillRect(obsX + 5, o.y + 10, 30, 12);
                    if (o.lane === currentLane && Math.abs(o.y - playerY) < 45) {
                        alert('Авария! Твой счёт: ' + score); currentLane = 1; obstacles = []; coins = []; score = 0; speed = 4;
                        document.getElementById('racingScore').innerText = score; document.getElementById('racingSpeed').innerText = '1.0'; break;
                    }
                    if (o.y > canvas.height) { obstacles.splice(oi, 1); score += 10; document.getElementById('racingScore').innerText = score; saveScoreAPI('racing', score); }
                }

                let playerX = lanes[currentLane] - 20;
                ctx.fillStyle = '#38bdf8'; ctx.fillRect(playerX, playerY, 40, 55);
                ctx.fillStyle = '#0f172a'; ctx.fillRect(playerX + 5, playerY + 15, 30, 15);
                ctx.fillStyle = '#ef4444'; ctx.fillRect(playerX + 4, playerY + 50, 8, 4); ctx.fillRect(playerX + 28, playerY + 50, 8, 4);
                animId = requestAnimationFrame(gameLoop);
            }
            gameLoop();
        }

        startSnake();
    </script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
async def get_portal():
    return HTML_CONTENT