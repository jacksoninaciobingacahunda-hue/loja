"""
LOJA Online — Sistema de Administração em Python
Servidor Flask com base de dados SQLite
Autor: Sistema gerado para LOJA Online Angola
"""

import sqlite3
import json
import os
import hashlib
import secrets
from datetime import datetime, timedelta
from functools import wraps
from flask import (
    Flask, render_template_string, request, redirect,
    url_for, session, jsonify, flash, g
)

# ─────────────────────────────────────────────
#  CONFIGURAÇÃO
# ─────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = secrets.token_hex(32)
DATABASE = os.path.join(os.path.dirname(__file__), 'loja.db')

ADMIN_USER = "admin"
ADMIN_PASS_HASH = hashlib.sha256("1234".encode()).hexdigest()  # altere "1234"

# ─────────────────────────────────────────────
#  BASE DE DADOS
# ─────────────────────────────────────────────
def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        db.executescript("""
            CREATE TABLE IF NOT EXISTS products (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                name     TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'geral',
                description TEXT DEFAULT '',
                price    REAL NOT NULL DEFAULT 0,
                stock    INTEGER NOT NULL DEFAULT 0,
                emoji    TEXT DEFAULT '📦',
                active   INTEGER DEFAULT 1,
                created_at TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS orders (
                id          TEXT PRIMARY KEY,
                client_name TEXT NOT NULL,
                client_tel  TEXT NOT NULL,
                client_email TEXT DEFAULT '',
                delivery_type TEXT DEFAULT 'entrega',
                delivery_address TEXT DEFAULT '',
                municipality TEXT DEFAULT '',
                subtotal    REAL DEFAULT 0,
                delivery_fee REAL DEFAULT 0,
                total       REAL DEFAULT 0,
                payment_ref TEXT DEFAULT '',
                payment_deadline TEXT DEFAULT '',
                status      TEXT DEFAULT 'pending',
                notes       TEXT DEFAULT '',
                created_at  TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS order_items (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id   TEXT NOT NULL,
                product_id INTEGER,
                product_name TEXT NOT NULL,
                product_emoji TEXT DEFAULT '📦',
                quantity   INTEGER NOT NULL DEFAULT 1,
                unit_price REAL NOT NULL DEFAULT 0,
                FOREIGN KEY (order_id) REFERENCES orders(id)
            );

            CREATE TABLE IF NOT EXISTS settings (
                key   TEXT PRIMARY KEY,
                value TEXT
            );

            CREATE TABLE IF NOT EXISTS activity_log (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                action     TEXT NOT NULL,
                details    TEXT DEFAULT '',
                created_at TEXT DEFAULT (datetime('now'))
            );
        """)

        # Inserir produtos de exemplo se vazio
        count = db.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        if count == 0:
            sample_products = [
                ('Smartphone Samsung A54', 'eletrónica', 'Tela 6.4", 8GB RAM, 256GB, câmara 50MP', 120000, 15, '📱'),
                ('Headphones Sony WH-1000XM5', 'eletrónica', 'Cancelamento de ruído premium, 30h bateria', 85000, 8, '🎧'),
                ('Camisa Oxford Masculina', 'vestuário', '100% algodão, várias cores disponíveis', 8500, 40, '👔'),
                ('Arroz Rei do Campo 5kg', 'alimentação', 'Arroz agulha longo, qualidade extra', 2800, 200, '🌾'),
                ('Sofá 3 Lugares Elegance', 'casa', 'Couro sintético, estrutura de madeira maciça', 250000, 5, '🛋️'),
                ('Tablet Lenovo Tab P11', 'eletrónica', '11", 4GB RAM, Wi-Fi, Android 12', 75000, 12, '📟'),
                ('Vestido Floral Feminino', 'vestuário', 'Tecido leve, ideal para ocasiões formais', 12000, 25, '👗'),
                ('Azeite Extra Virgem 1L', 'alimentação', 'Importado, pressão a frio, qualidade superior', 5500, 80, '🫙'),
            ]
            db.executemany(
                "INSERT INTO products (name,category,description,price,stock,emoji) VALUES (?,?,?,?,?,?)",
                sample_products
            )

        # Definições padrão
        defaults = [
            ('store_name', 'LOJA Online'),
            ('store_email', 'geral@lojaonline.ao'),
            ('store_phone', '+244 923 000 000'),
            ('store_whatsapp', '+244 923 000 000'),
            ('store_address', 'Rua da Prosperidade, Nº 42, Talatona, Luanda Sul'),
            ('store_instagram', '@lojaonline.ao'),
            ('store_facebook', '/lojaonlineangola'),
            ('store_hours_week', 'Segunda–Sexta: 08h – 17h'),
            ('store_hours_sat', 'Sábado: 09h – 13h'),
            ('store_hours_sun', 'Domingo: Encerrado'),
            ('multicaixa_entity', '11 333'),
            ('delivery_luanda', '500'),
            ('delivery_talatona', '800'),
            ('delivery_viana', '1200'),
            ('delivery_interior', '2000'),
            ('sobre_historia_titulo', 'A Nossa História'),
            ('sobre_historia_texto', 'Fundada em 2018 em Luanda, Angola, nascemos com a missão de facilitar o acesso a produtos de qualidade para todos os angolanos, através de uma plataforma digital simples e acessível.'),
            ('sobre_missao_titulo', 'Missão'),
            ('sobre_missao_texto', 'Proporcionar uma experiência de compra online rápida, segura e conveniente, conectando os angolanos a produtos de qualidade sem complicações.'),
            ('sobre_visao_titulo', 'Visão'),
            ('sobre_visao_texto', 'Ser a plataforma de e-commerce número um em Angola, referência de confiança, inovação e satisfação do cliente em toda a CPLP.'),
            ('sobre_valores_titulo', 'Valores'),
            ('sobre_valores_texto', 'Transparência e honestidade\nQualidade em tudo que fazemos\nRespeito pelo cliente\nInovação constante\nCompromisso social'),
            ('sobre_objetivos_titulo', 'Objetivos'),
            ('sobre_objetivos_texto', 'Servir todo o território angolano\nAlcançar 10 000 clientes activos\nParcerias com produtores locais\nReduzir tempo de entrega a 24h'),
            ('sobre_metas_titulo', 'Metas 2025–2026'),
            ('sobre_metas_texto', 'Expansão para 5 províncias\nLançamento de app móvel\nCertificação de qualidade ISO\nSatisfação do cliente: +95%'),
            ('mapa_google_embed', ''),
            ('mapa_label', 'Talatona, Luanda Sul, Angola'),
        ]
        for key, val in defaults:
            db.execute("INSERT OR IGNORE INTO settings (key,value) VALUES (?,?)", (key, val))

        db.commit()

# ─────────────────────────────────────────────
#  AUTENTICAÇÃO
# ─────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def log_action(action, details=""):
    try:
        db = get_db()
        db.execute("INSERT INTO activity_log (action,details) VALUES (?,?)", (action, details))
        db.commit()
    except:
        pass

# ─────────────────────────────────────────────
#  HELPERS
# ─────────────────────────────────────────────
def fmt_kz(value):
    try:
        return f"{float(value):,.0f}".replace(",", " ") + " Kz"
    except:
        return "0 Kz"

def get_settings():
    db = get_db()
    rows = db.execute("SELECT key, value FROM settings").fetchall()
    return {r['key']: r['value'] for r in rows}

# ─────────────────────────────────────────────
#  TEMPLATE HTML PRINCIPAL
# ─────────────────────────────────────────────
BASE_HTML = """<!DOCTYPE html>
<html lang="pt">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{{ title }} — Admin LOJA</title>
<style>
:root {
  --gold:#C9A84C; --gold-l:#E8C96A; --dark:#0F0F0F; --char:#1C1C1C;
  --gray:#2E2E2E; --mid:#555; --light:#F5F2EC; --white:#FFF;
  --accent:#D4572A; --success:#2E7D52; --info:#1d6fa5;
  --border:rgba(201,168,76,.25); --shadow:0 8px 40px rgba(0,0,0,.4);
}
*{margin:0;padding:0;box-sizing:border-box;}
body{font-family:'Segoe UI',sans-serif;background:var(--dark);color:var(--light);min-height:100vh;display:flex;}
a{color:inherit;text-decoration:none;}
::-webkit-scrollbar{width:6px;} ::-webkit-scrollbar-track{background:var(--char);}
::-webkit-scrollbar-thumb{background:var(--gold);border-radius:3px;}

/* SIDEBAR */
.sidebar{width:260px;min-height:100vh;background:var(--char);border-right:1px solid var(--border);
  display:flex;flex-direction:column;position:fixed;left:0;top:0;bottom:0;z-index:100;transition:.3s;}
.sidebar-logo{padding:1.5rem 1.5rem 1rem;border-bottom:1px solid var(--border);}
.sidebar-logo h1{font-size:1.4rem;color:var(--gold);letter-spacing:2px;font-weight:700;}
.sidebar-logo p{font-size:.75rem;color:#666;margin-top:.2rem;}
.sidebar-nav{flex:1;padding:1rem 0;overflow-y:auto;}
.nav-section{padding:.5rem 1.5rem .3rem;font-size:.65rem;letter-spacing:2px;color:#444;text-transform:uppercase;}
.sidebar-nav a{display:flex;align-items:center;gap:.8rem;padding:.7rem 1.5rem;color:#888;
  font-size:.88rem;transition:.2s;border-left:3px solid transparent;cursor:pointer;}
.sidebar-nav a:hover{color:var(--light);background:rgba(255,255,255,.04);}
.sidebar-nav a.active{color:var(--gold);border-left-color:var(--gold);background:rgba(201,168,76,.08);}
.sidebar-nav a .icon{font-size:1.1rem;width:22px;text-align:center;}
.sidebar-footer{padding:1rem 1.5rem;border-top:1px solid var(--border);}
.sidebar-footer .user{font-size:.85rem;color:var(--gold);font-weight:600;}
.sidebar-footer .logout{font-size:.75rem;color:#555;cursor:pointer;margin-top:.3rem;transition:.2s;}
.sidebar-footer .logout:hover{color:var(--accent);}

/* MAIN */
.main{margin-left:260px;flex:1;min-height:100vh;display:flex;flex-direction:column;}
.topbar{background:var(--char);border-bottom:1px solid var(--border);padding:1rem 2rem;
  display:flex;align-items:center;justify-content:space-between;position:sticky;top:0;z-index:50;}
.topbar h2{font-size:1.2rem;color:var(--light);}
.topbar .breadcrumb{font-size:.8rem;color:#555;}
.content{padding:2rem;flex:1;}

/* CARDS ESTATÍSTICAS */
.stats-row{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:1.5rem;margin-bottom:2rem;}
.stat-card{background:var(--char);border:1px solid var(--border);border-radius:6px;padding:1.5rem;position:relative;overflow:hidden;}
.stat-card::before{content:'';position:absolute;top:0;left:0;right:0;height:3px;background:linear-gradient(90deg,var(--gold),var(--gold-l));}
.stat-card .s-label{font-size:.7rem;letter-spacing:2px;text-transform:uppercase;color:#555;margin-bottom:.5rem;}
.stat-card .s-value{font-size:2rem;font-weight:700;color:var(--gold);}
.stat-card .s-sub{font-size:.75rem;color:#444;margin-top:.4rem;}
.stat-card.green::before{background:linear-gradient(90deg,#2E7D52,#5fc98d);}
.stat-card.green .s-value{color:#5fc98d;}
.stat-card.red::before{background:linear-gradient(90deg,var(--accent),#e8815a);}
.stat-card.red .s-value{color:#e8815a;}
.stat-card.blue::before{background:linear-gradient(90deg,#1d6fa5,#4ab0f5);}
.stat-card.blue .s-value{color:#4ab0f5;}

/* TABELAS */
.table-wrap{background:var(--char);border:1px solid var(--border);border-radius:6px;overflow:hidden;margin-bottom:1.5rem;}
.table-header{padding:1.2rem 1.5rem;border-bottom:1px solid var(--border);display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:1rem;}
.table-header h3{font-size:1rem;color:var(--gold);}
table{width:100%;border-collapse:collapse;}
th{background:var(--gray);padding:.85rem 1rem;text-align:left;font-size:.72rem;letter-spacing:1.5px;color:var(--gold);text-transform:uppercase;white-space:nowrap;}
td{padding:.85rem 1rem;border-bottom:1px solid rgba(255,255,255,.04);font-size:.85rem;color:#aaa;vertical-align:middle;}
tr:last-child td{border-bottom:none;}
tr:hover td{background:rgba(255,255,255,.02);}

/* FORMULÁRIOS */
.form-card{background:var(--char);border:1px solid var(--border);border-radius:6px;padding:1.5rem;margin-bottom:1.5rem;}
.form-card h3{font-size:1rem;color:var(--gold);margin-bottom:1.2rem;padding-bottom:.8rem;border-bottom:1px solid var(--border);}
.form-grid{display:grid;grid-template-columns:1fr 1fr;gap:1rem;}
.form-full{grid-column:1/-1;}
.form-group{display:flex;flex-direction:column;gap:.4rem;}
.form-group label{font-size:.75rem;color:#666;letter-spacing:.5px;text-transform:uppercase;}
.form-group input,.form-group select,.form-group textarea{
  background:#111;border:1px solid var(--border);color:var(--light);
  padding:.7rem 1rem;border-radius:4px;font-size:.9rem;font-family:inherit;transition:.2s;}
.form-group input:focus,.form-group select:focus,.form-group textarea:focus{
  outline:none;border-color:var(--gold);}
.form-group select option{background:var(--char);}
.form-group textarea{resize:vertical;min-height:80px;}

/* BOTÕES */
.btn{padding:.6rem 1.2rem;border:none;border-radius:4px;cursor:pointer;font-family:inherit;
  font-size:.85rem;font-weight:600;letter-spacing:.3px;transition:.2s;display:inline-flex;align-items:center;gap:.4rem;}
.btn-gold{background:var(--gold);color:var(--dark);}
.btn-gold:hover{background:var(--gold-l);}
.btn-outline{background:transparent;border:1px solid var(--border);color:#888;}
.btn-outline:hover{border-color:var(--gold);color:var(--gold);}
.btn-danger{background:var(--accent);color:#fff;}
.btn-danger:hover{background:#e8815a;}
.btn-success{background:var(--success);color:#fff;}
.btn-success:hover{background:#3a9e6a;}
.btn-info{background:var(--info);color:#fff;}
.btn-info:hover{background:#2589c7;}
.btn-sm{padding:.35rem .75rem;font-size:.78rem;}
.btn-row{display:flex;gap:.5rem;align-items:center;flex-wrap:wrap;}

/* BADGES */
.badge{display:inline-block;padding:.2rem .7rem;border-radius:20px;font-size:.72rem;font-weight:600;}
.badge-pending{background:rgba(201,168,76,.15);color:var(--gold);border:1px solid rgba(201,168,76,.3);}
.badge-confirmed{background:rgba(46,125,82,.15);color:#5fc98d;border:1px solid rgba(46,125,82,.3);}
.badge-cancelled{background:rgba(212,87,42,.15);color:#e8815a;border:1px solid rgba(212,87,42,.3);}
.badge-active{background:rgba(46,125,82,.15);color:#5fc98d;border:1px solid rgba(46,125,82,.3);}
.badge-inactive{background:rgba(85,85,85,.15);color:#888;border:1px solid rgba(85,85,85,.3);}

/* ALERTS */
.alert{padding:1rem 1.2rem;border-radius:4px;margin-bottom:1rem;font-size:.88rem;border-left:4px solid;}
.alert-success{background:rgba(46,125,82,.15);border-color:var(--success);color:#5fc98d;}
.alert-error{background:rgba(212,87,42,.15);border-color:var(--accent);color:#e8815a;}
.alert-info{background:rgba(29,111,165,.15);border-color:var(--info);color:#4ab0f5;}

/* SEARCH */
.search-bar{background:#111;border:1px solid var(--border);color:var(--light);
  padding:.6rem 1rem;border-radius:4px;font-size:.88rem;font-family:inherit;
  width:280px;transition:.2s;}
.search-bar:focus{outline:none;border-color:var(--gold);}
.search-bar::placeholder{color:#444;}

/* MODAL */
.modal-overlay{position:fixed;inset:0;background:rgba(0,0,0,.8);z-index:200;
  display:none;align-items:center;justify-content:center;padding:1rem;}
.modal-overlay.open{display:flex;}
.modal{background:var(--char);border:1px solid var(--border);border-radius:6px;
  width:100%;max-width:520px;padding:2rem;position:relative;}
.modal h3{color:var(--gold);margin-bottom:1rem;}
.modal-close{position:absolute;top:1rem;right:1rem;background:none;border:none;
  color:#555;font-size:1.3rem;cursor:pointer;}
.modal-close:hover{color:var(--light);}

/* LOGIN */
.login-page{min-height:100vh;display:flex;align-items:center;justify-content:center;
  background:radial-gradient(ellipse at center,#1a1208 0%,var(--dark) 70%);}
.login-box{background:var(--char);border:1px solid var(--border);border-radius:8px;
  padding:3rem;width:100%;max-width:420px;text-align:center;}
.login-box h1{font-size:2rem;color:var(--gold);margin-bottom:.3rem;letter-spacing:2px;}
.login-box p{color:#555;font-size:.88rem;margin-bottom:2rem;}
.login-box .form-group{text-align:left;margin-bottom:1rem;}
.login-submit{width:100%;background:var(--gold);color:var(--dark);border:none;
  padding:1rem;border-radius:4px;font-size:1rem;font-weight:700;cursor:pointer;
  letter-spacing:1px;text-transform:uppercase;transition:.2s;margin-top:.5rem;}
.login-submit:hover{background:var(--gold-l);}
.login-hint{margin-top:1rem;font-size:.75rem;color:#333;}

/* PAGINAÇÃO */
.pagination{display:flex;gap:.3rem;margin-top:1rem;align-items:center;}
.page-btn{background:var(--char);border:1px solid var(--border);color:#888;
  padding:.4rem .8rem;border-radius:4px;cursor:pointer;font-size:.8rem;transition:.2s;}
.page-btn:hover,.page-btn.active{background:var(--gold);border-color:var(--gold);color:var(--dark);}

/* TABS */
.tabs{display:flex;gap:.3rem;margin-bottom:1.5rem;border-bottom:1px solid var(--border);padding-bottom:0;}
.tab-btn{background:transparent;border:none;color:#555;padding:.7rem 1.2rem;
  cursor:pointer;font-size:.88rem;font-family:inherit;border-bottom:2px solid transparent;transition:.2s;}
.tab-btn:hover{color:var(--light);}
.tab-btn.active{color:var(--gold);border-bottom-color:var(--gold);}
.tab-content{display:none;} .tab-content.active{display:block;}

/* PROGRESS BAR */
.progress{background:var(--gray);border-radius:4px;height:8px;overflow:hidden;margin-top:.4rem;}
.progress-bar{height:100%;background:linear-gradient(90deg,var(--gold),var(--gold-l));border-radius:4px;transition:.5s;}

/* EMPTY STATE */
.empty-state{text-align:center;padding:4rem 2rem;color:#444;}
.empty-state .icon{font-size:3rem;margin-bottom:1rem;}

/* CHART PLACEHOLDER */
.chart-placeholder{background:var(--gray);border-radius:4px;height:200px;
  display:flex;align-items:center;justify-content:center;color:#444;font-size:.9rem;}

/* RESPONSIVE */
@media(max-width:900px){
  .sidebar{width:60px;} .sidebar-logo p,.sidebar-nav a span,.nav-section,.sidebar-footer .user{display:none;}
  .sidebar-nav a{justify-content:center;padding:.7rem;} .main{margin-left:60px;}
  .form-grid{grid-template-columns:1fr;} .stats-row{grid-template-columns:1fr 1fr;}
}
@media(max-width:600px){
  .stats-row{grid-template-columns:1fr;} .main{margin-left:0;}
  .sidebar{display:none;} .content{padding:1rem;}
}

/* PRODUCT EMOJI */
.p-emoji{font-size:1.8rem;width:44px;height:44px;background:var(--gray);border-radius:6px;
  display:flex;align-items:center;justify-content:center;}

/* STOCK BAR */
.stock-ok{color:#5fc98d;} .stock-low{color:var(--gold);} .stock-empty{color:var(--accent);}

/* LOG */
.log-item{padding:.7rem 1rem;border-bottom:1px solid rgba(255,255,255,.04);display:flex;gap:1rem;align-items:start;}
.log-time{font-size:.72rem;color:#444;white-space:nowrap;min-width:130px;}
.log-action{font-size:.85rem;color:#aaa;}

/* ORDER DETAIL */
.order-detail-grid{display:grid;grid-template-columns:1fr 1fr;gap:1.5rem;margin-bottom:1.5rem;}
.detail-block{background:var(--gray);border-radius:4px;padding:1.2rem;}
.detail-block h4{font-size:.7rem;letter-spacing:2px;color:var(--gold);text-transform:uppercase;margin-bottom:.8rem;}
.detail-block p{font-size:.88rem;color:#aaa;line-height:1.7;}
</style>
</head>
<body>

{% if not session.get('admin_logged_in') %}
  {{ content | safe }}
{% else %}
<!-- SIDEBAR -->
<nav class="sidebar">
  <div class="sidebar-logo">
    <h1>LOJA</h1>
    <p>Painel de Administração</p>
  </div>
  <div class="sidebar-nav">
    <div class="nav-section">Principal</div>
    <a href="/admin/" class="{{ 'active' if active=='dashboard' else '' }}">
      <span class="icon">📊</span><span>Dashboard</span>
    </a>
    <div class="nav-section">Loja</div>
    <a href="/admin/produtos" class="{{ 'active' if active=='produtos' else '' }}">
      <span class="icon">📦</span><span>Produtos</span>
    </a>
    <a href="/admin/encomendas" class="{{ 'active' if active=='encomendas' else '' }}">
      <span class="icon">📋</span><span>Encomendas</span>
    </a>
    <div class="nav-section">Gestão</div>
    <a href="/admin/relatorios" class="{{ 'active' if active=='relatorios' else '' }}">
      <span class="icon">📈</span><span>Relatórios</span>
    </a>
    <a href="/admin/definicoes" class="{{ 'active' if active=='definicoes' else '' }}">
      <span class="icon">⚙️</span><span>Definições & Conteúdo</span>
    </a>
    <a href="/admin/log" class="{{ 'active' if active=='log' else '' }}">
      <span class="icon">📝</span><span>Registo de Actividade</span>
    </a>
    <div class="nav-section">Site</div>
    <a href="/" target="_blank">
      <span class="icon">🌐</span><span>Ver Loja</span>
    </a>
  </div>
  <div class="sidebar-footer">
    <div class="user">👤 {{ session.get('admin_user','admin') }}</div>
    <a href="/admin/logout" class="logout">⎋ Terminar Sessão</a>
  </div>
</nav>

<!-- MAIN -->
<div class="main">
  <div class="topbar">
    <div>
      <h2>{{ title }}</h2>
      <div class="breadcrumb">Admin / {{ title }}</div>
    </div>
    <div style="display:flex;gap:.8rem;align-items:center;">
      <span style="font-size:.8rem;color:#444;">{{ now }}</span>
    </div>
  </div>
  <div class="content">
    {% for msg in get_flashed_messages(with_categories=True) %}
      <div class="alert alert-{{ msg[0] }}">{{ msg[1] }}</div>
    {% endfor %}
    {{ content | safe }}
  </div>
</div>
{% endif %}

<script>
function confirmDelete(msg, url) {
  if(confirm(msg)) window.location.href = url;
}
function openModal(id){ document.getElementById(id).classList.add('open'); }
function closeModal(id){ document.getElementById(id).classList.remove('open'); }
function switchTab(group, name) {
  document.querySelectorAll('.tab-content[data-group="'+group+'"]').forEach(t=>t.classList.remove('active'));
  document.querySelectorAll('.tab-btn[data-group="'+group+'"]').forEach(b=>b.classList.remove('active'));
  document.getElementById('tab-'+name).classList.add('active');
  event.target.classList.add('active');
}
// Search filter for tables
function searchTable(inputId, tableId) {
  const val = document.getElementById(inputId).value.toLowerCase();
  document.querySelectorAll('#'+tableId+' tbody tr').forEach(row => {
    row.style.display = row.textContent.toLowerCase().includes(val) ? '' : 'none';
  });
}
</script>
</body>
</html>"""


def render(title, content, active=""):
    now_str = datetime.now().strftime("%d/%m/%Y %H:%M")
    return render_template_string(
        BASE_HTML,
        title=title,
        content=content,
        active=active,
        now=now_str,
        session=session
    )

# ─────────────────────────────────────────────
#  ROTAS — LOGIN / LOGOUT
# ─────────────────────────────────────────────
@app.route("/admin/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        u = request.form.get("username","")
        p = request.form.get("password","")
        if u == ADMIN_USER and hashlib.sha256(p.encode()).hexdigest() == ADMIN_PASS_HASH:
            session['admin_logged_in'] = True
            session['admin_user'] = u
            log_action("LOGIN", f"Utilizador '{u}' entrou no sistema")
            return redirect(url_for("dashboard"))
        else:
            flash("Credenciais incorrectas. Tente novamente.", "error")

    html = """
    <div class="login-page">
      <div class="login-box">
        <h1>LOJA</h1>
        <p>Área de Administração</p>
        <form method="post">
          <div class="form-group">
            <label>UTILIZADOR</label>
            <input type="text" name="username" placeholder="admin" required autofocus>
          </div>
          <div class="form-group">
            <label>PALAVRA-PASSE</label>
            <input type="password" name="password" placeholder="••••••" required>
          </div>
          <button type="submit" class="login-submit">Entrar →</button>
        </form>
        <p class="login-hint">Demo: admin / 1234</p>
      </div>
    </div>
    """
    return render("Login", html)

@app.route("/admin/logout")
def logout():
    log_action("LOGOUT", f"Utilizador '{session.get('admin_user')}' saiu")
    session.clear()
    return redirect(url_for("login"))

# ─────────────────────────────────────────────
#  ROTAS — DASHBOARD
# ─────────────────────────────────────────────
@app.route("/admin/")
@app.route("/admin")
@login_required
def dashboard():
    db = get_db()
    total_products = db.execute("SELECT COUNT(*) FROM products WHERE active=1").fetchone()[0]
    total_orders   = db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    pending        = db.execute("SELECT COUNT(*) FROM orders WHERE status='pending'").fetchone()[0]
    confirmed      = db.execute("SELECT COUNT(*) FROM orders WHERE status='confirmed'").fetchone()[0]
    revenue        = db.execute("SELECT COALESCE(SUM(total),0) FROM orders WHERE status='confirmed'").fetchone()[0]
    low_stock      = db.execute("SELECT COUNT(*) FROM products WHERE stock<=5 AND active=1").fetchone()[0]

    recent_orders  = db.execute("""
        SELECT id, client_name, total, status, created_at
        FROM orders ORDER BY created_at DESC LIMIT 6
    """).fetchall()

    top_products = db.execute("""
        SELECT product_name, SUM(quantity) as total_qty
        FROM order_items GROUP BY product_name ORDER BY total_qty DESC LIMIT 5
    """).fetchall()

    recent_log = db.execute(
        "SELECT action, details, created_at FROM activity_log ORDER BY created_at DESC LIMIT 8"
    ).fetchall()

    status_labels = {"pending":"Pendente","confirmed":"Confirmado","cancelled":"Cancelado"}

    html = f"""
    <div class="stats-row">
      <div class="stat-card">
        <div class="s-label">Total Encomendas</div>
        <div class="s-value">{total_orders}</div>
        <div class="s-sub">{confirmed} confirmadas · {pending} pendentes</div>
      </div>
      <div class="stat-card green">
        <div class="s-label">Receita Confirmada</div>
        <div class="s-value">{fmt_kz(revenue)}</div>
        <div class="s-sub">Encomendas pagas e confirmadas</div>
      </div>
      <div class="stat-card" style="--c:var(--gold)">
        <div class="s-label">Produtos Activos</div>
        <div class="s-value">{total_products}</div>
        <div class="s-sub">{low_stock} com stock baixo (≤5)</div>
      </div>
      <div class="stat-card {'red' if pending > 0 else ''}">
        <div class="s-label">Aguardam Confirmação</div>
        <div class="s-value">{pending}</div>
        <div class="s-sub">Pagamentos por verificar</div>
      </div>
    </div>

    <div style="display:grid;grid-template-columns:1.5fr 1fr;gap:1.5rem;margin-bottom:1.5rem;">
      <!-- Encomendas recentes -->
      <div class="table-wrap">
        <div class="table-header">
          <h3>📋 Encomendas Recentes</h3>
          <a href="/admin/encomendas" class="btn btn-outline btn-sm">Ver todas</a>
        </div>
        <table>
          <thead><tr><th>Nº</th><th>Cliente</th><th>Total</th><th>Estado</th></tr></thead>
          <tbody>
    """
    if recent_orders:
        for o in recent_orders:
            badge = status_labels.get(o['status'], o['status'])
            html += f"""<tr>
              <td><a href="/admin/encomendas/{o['id']}" style="color:var(--gold)">{o['id']}</a></td>
              <td>{o['client_name']}</td>
              <td>{fmt_kz(o['total'])}</td>
              <td><span class="badge badge-{o['status']}">{badge}</span></td>
            </tr>"""
    else:
        html += '<tr><td colspan="4" style="text-align:center;color:#555;">Sem encomendas ainda.</td></tr>'

    html += """
          </tbody>
        </table>
      </div>

      <!-- Top produtos -->
      <div class="table-wrap">
        <div class="table-header">
          <h3>🏆 Mais Vendidos</h3>
        </div>
        <table>
          <thead><tr><th>Produto</th><th>Qtd Vendida</th></tr></thead>
          <tbody>
    """
    if top_products:
        for p in top_products:
            html += f'<tr><td>{p["product_name"]}</td><td><strong style="color:var(--gold)">{p["total_qty"]}</strong></td></tr>'
    else:
        html += '<tr><td colspan="2" style="text-align:center;color:#555;">Sem dados.</td></tr>'

    html += """
          </tbody>
        </table>
      </div>
    </div>

    <!-- Registo de actividade -->
    <div class="table-wrap">
      <div class="table-header">
        <h3>📝 Actividade Recente</h3>
        <a href="/admin/log" class="btn btn-outline btn-sm">Ver tudo</a>
      </div>
      <div>
    """
    for l in recent_log:
        html += f"""<div class="log-item">
          <span class="log-time">{l['created_at'][:16]}</span>
          <span class="log-action"><strong style="color:var(--gold)">{l['action']}</strong> — {l['details']}</span>
        </div>"""
    if not recent_log:
        html += '<div class="empty-state"><div class="icon">📝</div><p>Sem actividade registada.</p></div>'
    html += "</div></div>"

    return render("Dashboard", html, "dashboard")

# ─────────────────────────────────────────────
#  ROTAS — PRODUTOS
# ─────────────────────────────────────────────
@app.route("/admin/produtos", methods=["GET","POST"])
@login_required
def produtos():
    db = get_db()

    if request.method == "POST":
        action = request.form.get("action")
        if action == "add":
            name  = request.form.get("name","").strip()
            cat   = request.form.get("category","geral")
            desc  = request.form.get("description","").strip()
            price = float(request.form.get("price",0) or 0)
            stock = int(request.form.get("stock",0) or 0)
            emoji = request.form.get("emoji","📦").strip() or "📦"
            if name and price > 0:
                db.execute(
                    "INSERT INTO products (name,category,description,price,stock,emoji) VALUES (?,?,?,?,?,?)",
                    (name, cat, desc, price, stock, emoji)
                )
                db.commit()
                log_action("PRODUTO ADICIONADO", f"'{name}' — {fmt_kz(price)}")
                flash(f"Produto '{name}' adicionado com sucesso!", "success")
            else:
                flash("Preencha o nome e preço do produto.", "error")
        return redirect(url_for("produtos"))

    search = request.args.get("q","")
    cat_filter = request.args.get("cat","")
    query = "SELECT * FROM products WHERE 1=1"
    params = []
    if search:
        query += " AND (name LIKE ? OR description LIKE ?)"
        params += [f"%{search}%", f"%{search}%"]
    if cat_filter:
        query += " AND category=?"
        params.append(cat_filter)
    query += " ORDER BY id DESC"
    prods = db.execute(query, params).fetchall()

    categories = [r[0] for r in db.execute("SELECT DISTINCT category FROM products").fetchall()]

    def stock_class(s):
        if s == 0: return "stock-empty"
        if s <= 5: return "stock-low"
        return "stock-ok"

    html = f"""
    <div class="form-card">
      <h3>➕ Adicionar Novo Produto</h3>
      <form method="post">
        <input type="hidden" name="action" value="add">
        <div class="form-grid">
          <div class="form-group">
            <label>Nome *</label>
            <input type="text" name="name" placeholder="Ex: Smartphone Samsung A54" required>
          </div>
          <div class="form-group">
            <label>Categoria *</label>
            <select name="category">
              <option value="eletrónica">Eletrónica</option>
              <option value="vestuário">Vestuário</option>
              <option value="alimentação">Alimentação</option>
              <option value="casa">Casa & Jardim</option>
              <option value="geral">Geral</option>
            </select>
          </div>
          <div class="form-group form-full">
            <label>Descrição</label>
            <input type="text" name="description" placeholder="Breve descrição do produto">
          </div>
          <div class="form-group">
            <label>Preço (Kz) *</label>
            <input type="number" name="price" placeholder="5000" min="0" required>
          </div>
          <div class="form-group">
            <label>Stock Inicial</label>
            <input type="number" name="stock" placeholder="100" min="0">
          </div>
          <div class="form-group">
            <label>Emoji / Ícone</label>
            <input type="text" name="emoji" placeholder="📱" maxlength="5">
          </div>
        </div>
        <div class="btn-row" style="margin-top:1rem;">
          <button type="submit" class="btn btn-gold">💾 Guardar Produto</button>
          <button type="reset" class="btn btn-outline">🔄 Limpar</button>
        </div>
      </form>
    </div>

    <div class="table-wrap">
      <div class="table-header">
        <h3>📦 Catálogo de Produtos ({len(prods)})</h3>
        <div style="display:flex;gap:.5rem;flex-wrap:wrap;">
          <form method="get" style="display:flex;gap:.5rem;">
            <input class="search-bar" name="q" value="{search}" placeholder="Pesquisar produto...">
            <select name="cat" style="background:#111;border:1px solid var(--border);color:var(--light);padding:.5rem;border-radius:4px;font-family:inherit;">
              <option value="">Todas as categorias</option>
              {"".join(f'<option value="{c}" {"selected" if c==cat_filter else ""}>{c.title()}</option>' for c in categories)}
            </select>
            <button class="btn btn-outline btn-sm" type="submit">Filtrar</button>
          </form>
        </div>
      </div>
      <table>
        <thead>
          <tr><th>ID</th><th>Emoji</th><th>Nome</th><th>Categoria</th><th>Preço</th><th>Stock</th><th>Estado</th><th>Acções</th></tr>
        </thead>
        <tbody>
    """
    for p in prods:
        sc = stock_class(p['stock'])
        badge = f'<span class="badge badge-{"active" if p["active"] else "inactive"}">{"Activo" if p["active"] else "Inactivo"}</span>'
        html += f"""<tr>
          <td style="color:#444">{p['id']}</td>
          <td><div class="p-emoji">{p['emoji']}</div></td>
          <td><strong style="color:var(--light)">{p['name']}</strong><br><span style="font-size:.75rem;color:#444">{p['description'][:40]}{'...' if len(p['description'])>40 else ''}</span></td>
          <td><span style="font-size:.75rem;color:var(--gold);text-transform:uppercase;letter-spacing:1px">{p['category']}</span></td>
          <td style="color:var(--gold);font-weight:600">{fmt_kz(p['price'])}</td>
          <td class="{sc}"><strong>{p['stock']}</strong></td>
          <td>{badge}</td>
          <td>
            <div class="btn-row">
              <a href="/admin/produtos/{p['id']}/editar" class="btn btn-gold btn-sm">✏️ Editar</a>
              <a href="/admin/produtos/{p['id']}/toggle" class="btn btn-outline btn-sm">{'🔴' if p['active'] else '🟢'}</a>
              <button onclick="confirmDelete('Remover o produto \\'{p['name']}\\'?','/admin/produtos/{p['id']}/remover')" class="btn btn-danger btn-sm">🗑</button>
            </div>
          </td>
        </tr>"""

    if not prods:
        html += '<tr><td colspan="8"><div class="empty-state"><div class="icon">📦</div><p>Nenhum produto encontrado.</p></div></td></tr>'

    html += "</tbody></table></div>"
    return render("Produtos", html, "produtos")

@app.route("/admin/produtos/<int:pid>/editar", methods=["GET","POST"])
@login_required
def editar_produto(pid):
    db = get_db()
    p = db.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
    if not p:
        flash("Produto não encontrado.", "error")
        return redirect(url_for("produtos"))

    if request.method == "POST":
        name  = request.form.get("name","").strip()
        cat   = request.form.get("category","geral")
        desc  = request.form.get("description","").strip()
        price = float(request.form.get("price",0) or 0)
        stock = int(request.form.get("stock",0) or 0)
        emoji = request.form.get("emoji","📦").strip() or "📦"
        db.execute("""
            UPDATE products SET name=?,category=?,description=?,price=?,stock=?,emoji=?
            WHERE id=?
        """, (name, cat, desc, price, stock, emoji, pid))
        db.commit()
        log_action("PRODUTO EDITADO", f"ID {pid} — '{name}'")
        flash(f"Produto '{name}' actualizado!", "success")
        return redirect(url_for("produtos"))

    html = f"""
    <div class="form-card" style="max-width:700px;">
      <h3>✏️ Editar Produto — {p['name']}</h3>
      <form method="post">
        <div class="form-grid">
          <div class="form-group">
            <label>Nome *</label>
            <input type="text" name="name" value="{p['name']}" required>
          </div>
          <div class="form-group">
            <label>Categoria</label>
            <select name="category">
              {"".join(f'<option value="{c}" {"selected" if c==p["category"] else ""}>{c.title()}</option>' for c in ["eletrónica","vestuário","alimentação","casa","geral"])}
            </select>
          </div>
          <div class="form-group form-full">
            <label>Descrição</label>
            <input type="text" name="description" value="{p['description']}">
          </div>
          <div class="form-group">
            <label>Preço (Kz) *</label>
            <input type="number" name="price" value="{p['price']}" min="0" required>
          </div>
          <div class="form-group">
            <label>Stock</label>
            <input type="number" name="stock" value="{p['stock']}" min="0">
          </div>
          <div class="form-group">
            <label>Emoji</label>
            <input type="text" name="emoji" value="{p['emoji']}" maxlength="5">
          </div>
        </div>
        <div class="btn-row" style="margin-top:1rem;">
          <button type="submit" class="btn btn-gold">💾 Guardar Alterações</button>
          <a href="/admin/produtos" class="btn btn-outline">← Cancelar</a>
        </div>
      </form>
    </div>"""
    return render(f"Editar Produto", html, "produtos")

@app.route("/admin/produtos/<int:pid>/remover")
@login_required
def remover_produto(pid):
    db = get_db()
    p = db.execute("SELECT name FROM products WHERE id=?", (pid,)).fetchone()
    if p:
        db.execute("DELETE FROM products WHERE id=?", (pid,))
        db.commit()
        log_action("PRODUTO REMOVIDO", f"ID {pid} — '{p['name']}'")
        flash(f"Produto removido.", "error")
    return redirect(url_for("produtos"))

@app.route("/admin/produtos/<int:pid>/toggle")
@login_required
def toggle_produto(pid):
    db = get_db()
    db.execute("UPDATE products SET active = 1-active WHERE id=?", (pid,))
    db.commit()
    log_action("PRODUTO TOGGLE", f"ID {pid} activo/inactivo alterado")
    return redirect(url_for("produtos"))

# ─────────────────────────────────────────────
#  ROTAS — ENCOMENDAS
# ─────────────────────────────────────────────
@app.route("/admin/encomendas")
@login_required
def encomendas():
    db = get_db()
    status_filter = request.args.get("status","")
    search = request.args.get("q","")

    query = "SELECT * FROM orders WHERE 1=1"
    params = []
    if status_filter:
        query += " AND status=?"
        params.append(status_filter)
    if search:
        query += " AND (id LIKE ? OR client_name LIKE ? OR client_tel LIKE ?)"
        params += [f"%{search}%"]*3
    query += " ORDER BY created_at DESC"
    ords = db.execute(query, params).fetchall()

    counts = {r['status']: r['cnt'] for r in db.execute(
        "SELECT status, COUNT(*) as cnt FROM orders GROUP BY status"
    ).fetchall()}

    status_labels = {"pending":"Pendente","confirmed":"Confirmado","cancelled":"Cancelado"}

    html = f"""
    <div class="stats-row" style="grid-template-columns:repeat(3,1fr);margin-bottom:1.5rem;">
      <div class="stat-card">
        <div class="s-label">Total</div>
        <div class="s-value">{sum(counts.values()) if counts else 0}</div>
      </div>
      <div class="stat-card red">
        <div class="s-label">Pendentes</div>
        <div class="s-value">{counts.get('pending',0)}</div>
      </div>
      <div class="stat-card green">
        <div class="s-label">Confirmadas</div>
        <div class="s-value">{counts.get('confirmed',0)}</div>
      </div>
    </div>

    <div class="table-wrap">
      <div class="table-header">
        <h3>📋 Encomendas ({len(ords)})</h3>
        <form method="get" style="display:flex;gap:.5rem;flex-wrap:wrap;">
          <input class="search-bar" name="q" value="{search}" placeholder="Pesquisar...">
          <select name="status" style="background:#111;border:1px solid var(--border);color:var(--light);padding:.5rem;border-radius:4px;font-family:inherit;">
            <option value="">Todos os estados</option>
            <option value="pending" {"selected" if status_filter=="pending" else ""}>Pendentes</option>
            <option value="confirmed" {"selected" if status_filter=="confirmed" else ""}>Confirmadas</option>
            <option value="cancelled" {"selected" if status_filter=="cancelled" else ""}>Canceladas</option>
          </select>
          <button class="btn btn-outline btn-sm">Filtrar</button>
        </form>
      </div>
      <table>
        <thead>
          <tr><th>Nº Fatura</th><th>Cliente</th><th>Telefone</th><th>Total</th><th>Entrega</th><th>Data</th><th>Estado</th><th>Acções</th></tr>
        </thead>
        <tbody>
    """
    for o in ords:
        sl = status_labels.get(o['status'], o['status'])
        html += f"""<tr>
          <td><a href="/admin/encomendas/{o['id']}" style="color:var(--gold);font-weight:600">{o['id']}</a></td>
          <td>{o['client_name']}</td>
          <td>{o['client_tel']}</td>
          <td style="color:var(--gold);font-weight:600">{fmt_kz(o['total'])}</td>
          <td style="font-size:.8rem">{o['delivery_type']}</td>
          <td style="font-size:.8rem;color:#555">{o['created_at'][:16]}</td>
          <td><span class="badge badge-{o['status']}">{sl}</span></td>
          <td>
            <div class="btn-row">
              <a href="/admin/encomendas/{o['id']}" class="btn btn-info btn-sm">👁 Ver</a>
              {"" if o['status']!='pending' else f'<a href="/admin/encomendas/{o["id"]}/confirmar" class="btn btn-success btn-sm" onclick="return confirm(\'Confirmar pagamento da encomenda {o["id"]}?\')">✔ Confirmar</a>'}
              {"" if o['status']=='cancelled' else f'<a href="/admin/encomendas/{o["id"]}/cancelar" class="btn btn-danger btn-sm" onclick="return confirm(\'Cancelar encomenda {o["id"]}?\')">✖</a>'}
            </div>
          </td>
        </tr>"""

    if not ords:
        html += '<tr><td colspan="8"><div class="empty-state"><div class="icon">📋</div><p>Nenhuma encomenda encontrada.</p></div></td></tr>'

    html += "</tbody></table></div>"
    return render("Encomendas", html, "encomendas")

@app.route("/admin/encomendas/<oid>")
@login_required
def ver_encomenda(oid):
    db = get_db()
    o = db.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
    if not o:
        flash("Encomenda não encontrada.", "error")
        return redirect(url_for("encomendas"))

    items = db.execute("SELECT * FROM order_items WHERE order_id=?", (oid,)).fetchall()
    status_labels = {"pending":"⏳ Pendente","confirmed":"✅ Confirmado","cancelled":"❌ Cancelado"}
    sl = status_labels.get(o['status'], o['status'])

    items_html = "".join(f"""<tr>
      <td>{i['product_emoji']} {i['product_name']}</td>
      <td>{i['quantity']}</td>
      <td>{fmt_kz(i['unit_price'])}</td>
      <td style="color:var(--gold);font-weight:600">{fmt_kz(i['unit_price']*i['quantity'])}</td>
    </tr>""" for i in items)

    if not items_html:
        items_html = '<tr><td colspan="4" style="color:#555;text-align:center">Itens não registados (encomenda antiga)</td></tr>'

    html = f"""
    <div style="display:flex;gap:1rem;margin-bottom:1.5rem;flex-wrap:wrap;">
      <a href="/admin/encomendas" class="btn btn-outline">← Voltar</a>
      {"" if o['status']!='pending' else f'<a href="/admin/encomendas/{oid}/confirmar" class="btn btn-success" onclick="return confirm(\'Confirmar pagamento?\')">✔ Confirmar Pagamento</a>'}
      {"" if o['status']=='cancelled' else f'<a href="/admin/encomendas/{oid}/cancelar" class="btn btn-danger" onclick="return confirm(\'Cancelar esta encomenda?\')">✖ Cancelar</a>'}
      <a href="/admin/encomendas/{oid}/fatura" class="btn btn-gold">🖨️ Ver Fatura</a>
    </div>

    <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:1rem;margin-bottom:1.5rem;">
      <div class="form-card">
        <h3>👤 Cliente</h3>
        <p style="color:#aaa;line-height:1.9;font-size:.9rem">
          <strong style="color:var(--light)">{o['client_name']}</strong><br>
          📞 {o['client_tel']}<br>
          ✉️ {o['client_email'] or '—'}
        </p>
      </div>
      <div class="form-card">
        <h3>🚚 Entrega</h3>
        <p style="color:#aaa;line-height:1.9;font-size:.9rem">
          Tipo: <strong style="color:var(--gold)">{o['delivery_type'].title()}</strong><br>
          Morada: {o['delivery_address'] or '—'}<br>
          Município: {o['municipality'] or '—'}<br>
          Taxa: {fmt_kz(o['delivery_fee'])}
        </p>
      </div>
      <div class="form-card">
        <h3>💳 Pagamento</h3>
        <p style="color:#aaa;line-height:1.9;font-size:.9rem">
          Estado: <span class="badge badge-{o['status']}">{sl}</span><br>
          Ref. Multicaixa: <strong style="color:var(--gold);font-family:monospace">{o['payment_ref'] or '—'}</strong><br>
          Prazo: {o['payment_deadline'] or '—'}<br>
          Data: {o['created_at'][:16]}
        </p>
      </div>
    </div>

    <div class="table-wrap">
      <div class="table-header">
        <h3>📦 Itens da Encomenda</h3>
      </div>
      <table>
        <thead><tr><th>Produto</th><th>Qtd</th><th>Preço Unit.</th><th>Subtotal</th></tr></thead>
        <tbody>{items_html}</tbody>
        <tfoot>
          <tr>
            <td colspan="3" style="text-align:right;color:#888;padding:.85rem 1rem;">Subtotal</td>
            <td style="color:var(--gold);font-weight:600">{fmt_kz(o['subtotal'])}</td>
          </tr>
          <tr>
            <td colspan="3" style="text-align:right;color:#888;padding:.85rem 1rem;">Entrega</td>
            <td style="color:var(--gold)">{fmt_kz(o['delivery_fee'])}</td>
          </tr>
          <tr>
            <td colspan="3" style="text-align:right;font-weight:700;padding:.85rem 1rem;border-top:1px solid var(--border);">TOTAL</td>
            <td style="color:var(--gold);font-size:1.1rem;font-weight:700;border-top:1px solid var(--border)">{fmt_kz(o['total'])}</td>
          </tr>
        </tfoot>
      </table>
    </div>

    <!-- Notas -->
    <div class="form-card" style="max-width:600px;">
      <h3>📝 Notas da Encomenda</h3>
      <form method="post" action="/admin/encomendas/{oid}/notas">
        <div class="form-group">
          <textarea name="notes" placeholder="Adicionar notas internas...">{o['notes'] or ''}</textarea>
        </div>
        <button type="submit" class="btn btn-gold btn-sm" style="margin-top:.5rem;">💾 Guardar Notas</button>
      </form>
    </div>
    """
    return render(f"Encomenda {oid}", html, "encomendas")

@app.route("/admin/encomendas/<oid>/confirmar")
@login_required
def confirmar_encomenda(oid):
    db = get_db()
    db.execute("UPDATE orders SET status='confirmed' WHERE id=?", (oid,))
    db.commit()
    log_action("PAGAMENTO CONFIRMADO", f"Encomenda {oid}")
    flash(f"Pagamento da encomenda {oid} confirmado!", "success")
    return redirect(url_for("ver_encomenda", oid=oid))

@app.route("/admin/encomendas/<oid>/cancelar")
@login_required
def cancelar_encomenda(oid):
    db = get_db()
    db.execute("UPDATE orders SET status='cancelled' WHERE id=?", (oid,))
    db.commit()
    log_action("ENCOMENDA CANCELADA", f"Encomenda {oid}")
    flash(f"Encomenda {oid} cancelada.", "error")
    return redirect(url_for("ver_encomenda", oid=oid))

@app.route("/admin/encomendas/<oid>/notas", methods=["POST"])
@login_required
def notas_encomenda(oid):
    db = get_db()
    notes = request.form.get("notes","")
    db.execute("UPDATE orders SET notes=? WHERE id=?", (notes, oid))
    db.commit()
    flash("Notas guardadas.", "success")
    return redirect(url_for("ver_encomenda", oid=oid))

@app.route("/admin/encomendas/<oid>/fatura")
@login_required
def fatura_encomenda(oid):
    db = get_db()
    o = db.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
    if not o:
        flash("Encomenda não encontrada.", "error")
        return redirect(url_for("encomendas"))
    items = db.execute("SELECT * FROM order_items WHERE order_id=?", (oid,)).fetchall()
    s = get_settings()

    items_html = "".join(f"""<tr>
      <td style="padding:.7rem 1rem;">{i['product_emoji']} {i['product_name']}</td>
      <td style="padding:.7rem 1rem;">{i['quantity']}</td>
      <td style="padding:.7rem 1rem;">{fmt_kz(i['unit_price'])}</td>
      <td style="padding:.7rem 1rem;text-align:right">{fmt_kz(i['unit_price']*i['quantity'])}</td>
    </tr>""" for i in items)

    fatura_html = f"""<!DOCTYPE html>
<html lang="pt"><head><meta charset="UTF-8"><title>Fatura {oid}</title>
<style>
body{{font-family:'Segoe UI',sans-serif;background:#f5f5f5;padding:2rem;}}
.box{{max-width:750px;margin:0 auto;background:#fff;box-shadow:0 4px 20px rgba(0,0,0,.1);}}
.header{{background:#1C1C1C;color:#C9A84C;padding:2rem;display:flex;justify-content:space-between;}}
.header h1{{font-size:2rem;letter-spacing:2px;}} .header .co{{text-align:right;font-size:.85rem;color:#aaa;}}
.body{{padding:2rem;}} .meta{{display:grid;grid-template-columns:1fr 1fr;gap:2rem;margin-bottom:1.5rem;border-bottom:1px solid #eee;padding-bottom:1.5rem;}}
.meta h4{{font-size:.7rem;letter-spacing:2px;color:#C9A84C;margin-bottom:.5rem;}} .meta p{{font-size:.88rem;color:#555;line-height:1.7;}}
table{{width:100%;border-collapse:collapse;}} th{{background:#2E2E2E;color:#C9A84C;padding:.8rem 1rem;text-align:left;font-size:.75rem;letter-spacing:1px;}}
td{{border-bottom:1px solid #f0f0f0;color:#555;}}
.total-row{{display:flex;justify-content:space-between;padding:.4rem 0;font-size:.9rem;color:#888;}}
.total-row.grand{{font-weight:700;color:#1C1C1C;font-size:1.1rem;border-top:2px solid #C9A84C;padding-top:.8rem;margin-top:.5rem;}}
.total-row.grand span:last-child{{color:#C9A84C;}}
.ref-box{{background:#f9f9f9;border:1px solid #eee;padding:1.2rem;margin:1.5rem 0;}}
.ref-grid{{display:grid;grid-template-columns:1fr 1fr 1fr;gap:1rem;text-align:center;}}
.ref-item label{{display:block;font-size:.7rem;color:#999;margin-bottom:.3rem;text-transform:uppercase;letter-spacing:1px;}}
.ref-item strong{{font-size:1.1rem;font-family:monospace;}}
.footer{{border-top:1px solid #eee;padding:1rem;display:flex;justify-content:space-between;font-size:.8rem;color:#aaa;}}
@media print{{body{{background:#fff;padding:0;}} .no-print{{display:none;}}}}
</style></head><body>
<div class="no-print" style="margin-bottom:1rem;">
  <button onclick="window.print()" style="padding:.6rem 1.2rem;background:#C9A84C;border:none;border-radius:4px;cursor:pointer;font-weight:600;">🖨️ Imprimir</button>
  <a href="/admin/encomendas/{oid}" style="margin-left:.5rem;padding:.6rem 1.2rem;background:#2E2E2E;color:#fff;border-radius:4px;font-size:.88rem;">← Voltar</a>
</div>
<div class="box">
  <div class="header">
    <div><h1>FATURA</h1><p style="font-size:.8rem;color:#aaa;margin-top:.3rem">Nº {oid}</p><p style="font-size:.8rem;color:#aaa">Data: {o['created_at'][:10]}</p></div>
    <div class="co"><strong style="color:#C9A84C">{s.get('store_name','LOJA Online')}</strong><br>{s.get('store_address','')}<br>Tel: {s.get('store_phone','')}<br>{s.get('store_email','')}</div>
  </div>
  <div class="body">
    <div class="meta">
      <div><h4>Faturado a</h4><p><strong>{o['client_name']}</strong><br>{o['client_tel']}<br>{o['client_email'] or ''}</p></div>
      <div><h4>Entrega / Ref.</h4><p>Tipo: {o['delivery_type'].title()}<br>Morada: {o['delivery_address'] or 'Levantamento'}<br>Ref. Multicaixa: <strong>{o['payment_ref'] or '—'}</strong><br>Prazo: {o['payment_deadline'] or '—'}</p></div>
    </div>
    <table>
      <thead><tr><th>Produto</th><th>Qtd</th><th>Preço Unit.</th><th style="text-align:right">Subtotal</th></tr></thead>
      <tbody>{items_html or '<tr><td colspan="4" style="text-align:center;color:#aaa;">—</td></tr>'}</tbody>
    </table>
    <div style="display:flex;flex-direction:column;align-items:flex-end;margin-top:1.5rem;">
      <div class="total-row"><span>Subtotal</span><span style="min-width:120px;text-align:right">{fmt_kz(o['subtotal'])}</span></div>
      <div class="total-row"><span>Entrega</span><span style="min-width:120px;text-align:right">{fmt_kz(o['delivery_fee'])}</span></div>
      <div class="total-row grand"><span>TOTAL A PAGAR</span><span style="min-width:120px;text-align:right">{fmt_kz(o['total'])}</span></div>
    </div>
    <div class="ref-box">
      <h4 style="font-size:.8rem;letter-spacing:2px;color:#C9A84C;margin-bottom:.8rem;text-transform:uppercase">Dados para Pagamento Multicaixa</h4>
      <div class="ref-grid">
        <div class="ref-item"><label>Entidade</label><strong>{s.get('multicaixa_entity','11 333')}</strong></div>
        <div class="ref-item"><label>Referência</label><strong>{o['payment_ref'] or '—'}</strong></div>
        <div class="ref-item"><label>Prazo</label><strong>{o['payment_deadline'] or '—'}</strong></div>
      </div>
    </div>
    <div class="footer">
      <span>Estado: {"✅ Pagamento Confirmado" if o['status']=='confirmed' else "⏳ Aguarda Pagamento"}</span>
      <span>Obrigado pela sua compra!</span>
    </div>
  </div>
</div>
</body></html>"""
    from flask import Response
    return Response(fatura_html, mimetype="text/html")

# ─────────────────────────────────────────────
#  ROTAS — RELATÓRIOS
# ─────────────────────────────────────────────
@app.route("/admin/relatorios")
@login_required
def relatorios():
    db = get_db()
    confirmed = db.execute("SELECT COUNT(*),COALESCE(SUM(total),0) FROM orders WHERE status='confirmed'").fetchone()
    pending   = db.execute("SELECT COUNT(*) FROM orders WHERE status='pending'").fetchone()[0]
    cancelled = db.execute("SELECT COUNT(*) FROM orders WHERE status='cancelled'").fetchone()[0]

    top_prods = db.execute("""
        SELECT product_name, product_emoji, SUM(quantity) as total_qty, SUM(quantity*unit_price) as total_val
        FROM order_items GROUP BY product_name ORDER BY total_qty DESC LIMIT 10
    """).fetchall()

    by_month = db.execute("""
        SELECT strftime('%Y-%m', created_at) as month,
               COUNT(*) as total_orders,
               COALESCE(SUM(CASE WHEN status='confirmed' THEN total ELSE 0 END),0) as revenue
        FROM orders GROUP BY month ORDER BY month DESC LIMIT 12
    """).fetchall()

    by_cat = db.execute("""
        SELECT p.category, COUNT(DISTINCT o.id) as num_orders, SUM(oi.quantity) as total_qty
        FROM order_items oi
        JOIN products p ON oi.product_name=p.name
        JOIN orders o ON oi.order_id=o.id
        GROUP BY p.category ORDER BY total_qty DESC
    """).fetchall()

    html = f"""
    <div class="stats-row">
      <div class="stat-card green">
        <div class="s-label">Encomendas Confirmadas</div>
        <div class="s-value">{confirmed[0]}</div>
      </div>
      <div class="stat-card green">
        <div class="s-label">Receita Confirmada</div>
        <div class="s-value">{fmt_kz(confirmed[1])}</div>
      </div>
      <div class="stat-card red">
        <div class="s-label">Pendentes</div>
        <div class="s-value">{pending}</div>
      </div>
      <div class="stat-card">
        <div class="s-label">Canceladas</div>
        <div class="s-value">{cancelled}</div>
      </div>
    </div>

    <div style="display:grid;grid-template-columns:1.5fr 1fr;gap:1.5rem;margin-bottom:1.5rem;">
      <div class="table-wrap">
        <div class="table-header"><h3>🏆 Top 10 Produtos Mais Vendidos</h3></div>
        <table>
          <thead><tr><th>Produto</th><th>Qtd Vendida</th><th>Receita</th></tr></thead>
          <tbody>
    """
    max_qty = max((p['total_qty'] for p in top_prods), default=1)
    for p in top_prods:
        pct = int((p['total_qty'] / max_qty) * 100)
        html += f"""<tr>
          <td>{p['product_emoji']} {p['product_name']}</td>
          <td>
            <strong style="color:var(--gold)">{p['total_qty']}</strong>
            <div class="progress"><div class="progress-bar" style="width:{pct}%"></div></div>
          </td>
          <td style="color:var(--gold)">{fmt_kz(p['total_val'])}</td>
        </tr>"""
    if not top_prods:
        html += '<tr><td colspan="3" style="text-align:center;color:#555;">Sem dados.</td></tr>'
    html += """
          </tbody>
        </table>
      </div>

      <div class="table-wrap">
        <div class="table-header"><h3>📂 Por Categoria</h3></div>
        <table>
          <thead><tr><th>Categoria</th><th>Encomendas</th><th>Qtd</th></tr></thead>
          <tbody>
    """
    for c in by_cat:
        html += f'<tr><td style="color:var(--gold);text-transform:capitalize">{c["category"]}</td><td>{c["num_orders"]}</td><td><strong>{c["total_qty"]}</strong></td></tr>'
    if not by_cat:
        html += '<tr><td colspan="3" style="text-align:center;color:#555;">Sem dados.</td></tr>'

    html += """
          </tbody>
        </table></div>"""
    return render("Relatórios", html, "relatorios")

@app.route("/admin/definicoes", methods=["GET","POST"])
@login_required
def definicoes():
    db = get_db()
    if request.method == "POST":
        section = request.form.get("section")
        if section == "store":
            for key in ['store_name','store_email','store_phone','store_whatsapp',
                        'store_address','store_instagram','store_facebook',
                        'store_hours_week','store_hours_sat','store_hours_sun','multicaixa_entity']:
                val = request.form.get(key,"")
                db.execute("INSERT OR REPLACE INTO settings (key,value) VALUES (?,?)", (key,val))
            db.commit()
            log_action("DEFINIÇÕES ACTUALIZADAS", "Informações da loja")
            flash("Informações da loja actualizadas!", "success")
        elif section == "delivery":
            for key in ['delivery_luanda','delivery_talatona','delivery_viana','delivery_interior']:
                val = request.form.get(key,"0")
                db.execute("INSERT OR REPLACE INTO settings (key,value) VALUES (?,?)", (key,val))
            db.commit()
            log_action("TAXAS DE ENTREGA ACTUALIZADAS", "")
            flash("Taxas de entrega actualizadas!", "success")
        elif section == "sobre":
            for key in ['sobre_historia_titulo','sobre_historia_texto',
                        'sobre_missao_titulo','sobre_missao_texto',
                        'sobre_visao_titulo','sobre_visao_texto',
                        'sobre_valores_titulo','sobre_valores_texto',
                        'sobre_objetivos_titulo','sobre_objetivos_texto',
                        'sobre_metas_titulo','sobre_metas_texto',
                        'mapa_google_embed','mapa_label']:
                val = request.form.get(key,"")
                db.execute("INSERT OR REPLACE INTO settings (key,value) VALUES (?,?)", (key,val))
            db.commit()
            log_action("SOBRE NÓS ACTUALIZADO", "Conteúdo da página Sobre Nós")
            flash("Página Sobre Nós actualizada!", "success")
        elif section == "password":
            global ADMIN_PASS_HASH
            cur = request.form.get("current","")
            new = request.form.get("new","")
            conf = request.form.get("confirm","")
            if hashlib.sha256(cur.encode()).hexdigest() != ADMIN_PASS_HASH:
                flash("Palavra-passe actual incorrecta.", "error")
            elif new != conf:
                flash("As novas palavras-passe não coincidem.", "error")
            elif len(new) < 4:
                flash("A nova palavra-passe deve ter pelo menos 4 caracteres.", "error")
            else:
                ADMIN_PASS_HASH = hashlib.sha256(new.encode()).hexdigest()
                log_action("SENHA ALTERADA", "Senha do administrador foi alterada")
                flash("Palavra-passe alterada com sucesso!", "success")
        return redirect(url_for("definicoes"))

    s = get_settings()

    def esc(v): return (v or "").replace('"', '&quot;').replace("'", "&#39;")
    def ta(v): return (v or "").replace('<', '&lt;')

    html = f"""
    <div class="tabs">
      <button class="tab-btn active" data-group="def" onclick="switchTab('def','loja')">🏪 Loja</button>
      <button class="tab-btn" data-group="def" onclick="switchTab('def','entrega')">🚚 Entregas</button>
      <button class="tab-btn" data-group="def" onclick="switchTab('def','sobre')">📖 Sobre Nós</button>
      <button class="tab-btn" data-group="def" onclick="switchTab('def','senha')">🔒 Palavra-Passe</button>
    </div>

    <!-- TAB LOJA -->
    <div id="tab-loja" class="tab-content active" data-group="def">
      <div class="form-card" style="max-width:700px;">
        <h3>🏪 Informações e Contactos da Loja</h3>
        <form method="post">
          <input type="hidden" name="section" value="store">
          <div class="form-grid">
            <div class="form-group">
              <label>Nome da Loja</label>
              <input type="text" name="store_name" value="{esc(s.get("store_name",""))}">
            </div>
            <div class="form-group">
              <label>Entidade Multicaixa</label>
              <input type="text" name="multicaixa_entity" value="{esc(s.get("multicaixa_entity","11 333"))}">
            </div>
            <div class="form-group">
              <label>Email</label>
              <input type="email" name="store_email" value="{esc(s.get("store_email",""))}">
            </div>
            <div class="form-group">
              <label>Telefone</label>
              <input type="text" name="store_phone" value="{esc(s.get("store_phone",""))}">
            </div>
            <div class="form-group">
              <label>WhatsApp</label>
              <input type="text" name="store_whatsapp" value="{esc(s.get("store_whatsapp",""))}">
            </div>
            <div class="form-group">
              <label>Instagram</label>
              <input type="text" name="store_instagram" value="{esc(s.get("store_instagram",""))}" placeholder="@lojaonline.ao">
            </div>
            <div class="form-group">
              <label>Facebook</label>
              <input type="text" name="store_facebook" value="{esc(s.get("store_facebook",""))}" placeholder="/lojaonlineangola">
            </div>
            <div class="form-group form-full">
              <label>Endereço Completo</label>
              <input type="text" name="store_address" value="{esc(s.get("store_address",""))}">
            </div>
            <div class="form-group">
              <label>Horário Semana</label>
              <input type="text" name="store_hours_week" value="{esc(s.get("store_hours_week","Segunda–Sexta: 08h – 17h"))}" placeholder="Segunda–Sexta: 08h – 17h">
            </div>
            <div class="form-group">
              <label>Horário Sábado</label>
              <input type="text" name="store_hours_sat" value="{esc(s.get("store_hours_sat","Sábado: 09h – 13h"))}" placeholder="Sábado: 09h – 13h">
            </div>
            <div class="form-group">
              <label>Horário Domingo</label>
              <input type="text" name="store_hours_sun" value="{esc(s.get("store_hours_sun","Domingo: Encerrado"))}" placeholder="Domingo: Encerrado">
            </div>
          </div>
          <button type="submit" class="btn btn-gold" style="margin-top:1rem;">💾 Guardar Contactos</button>
        </form>
      </div>
    </div>

    <!-- TAB ENTREGAS -->
    <div id="tab-entrega" class="tab-content" data-group="def">
      <div class="form-card" style="max-width:500px;">
        <h3>🚚 Taxas de Entrega (Kz)</h3>
        <form method="post">
          <input type="hidden" name="section" value="delivery">
          <div class="form-group" style="margin-bottom:1rem;">
            <label>Luanda Centro</label>
            <input type="number" name="delivery_luanda" value="{s.get("delivery_luanda","500")}" min="0">
          </div>
          <div class="form-group" style="margin-bottom:1rem;">
            <label>Talatona / Miramar</label>
            <input type="number" name="delivery_talatona" value="{s.get("delivery_talatona","800")}" min="0">
          </div>
          <div class="form-group" style="margin-bottom:1rem;">
            <label>Viana / Cacuaco</label>
            <input type="number" name="delivery_viana" value="{s.get("delivery_viana","1200")}" min="0">
          </div>
          <div class="form-group" style="margin-bottom:1rem;">
            <label>Interior / Outras</label>
            <input type="number" name="delivery_interior" value="{s.get("delivery_interior","2000")}" min="0">
          </div>
          <button type="submit" class="btn btn-gold">💾 Guardar</button>
        </form>
      </div>
    </div>

    <!-- TAB SOBRE NÓS -->
    <div id="tab-sobre" class="tab-content" data-group="def">
      <div class="form-card">
        <h3>📖 Conteúdo da Página "Sobre Nós"</h3>
        <p style="font-size:.8rem;color:#666;margin-bottom:1.5rem;">Estes textos aparecem directamente no site. Nos campos de texto use uma linha por item para criar listas.</p>
        <form method="post">
          <input type="hidden" name="section" value="sobre">
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:1.5rem;">

            <div class="form-card" style="background:#111;border-color:rgba(201,168,76,.15);">
              <h3 style="font-size:.85rem;">📖 Bloco 1 — História</h3>
              <div class="form-group" style="margin-bottom:.8rem;">
                <label>Título</label>
                <input type="text" name="sobre_historia_titulo" value="{esc(s.get("sobre_historia_titulo","A Nossa História"))}">
              </div>
              <div class="form-group">
                <label>Texto</label>
                <textarea name="sobre_historia_texto" style="min-height:100px">{ta(s.get("sobre_historia_texto",""))}</textarea>
              </div>
            </div>

            <div class="form-card" style="background:#111;border-color:rgba(201,168,76,.15);">
              <h3 style="font-size:.85rem;">🎯 Bloco 2 — Missão</h3>
              <div class="form-group" style="margin-bottom:.8rem;">
                <label>Título</label>
                <input type="text" name="sobre_missao_titulo" value="{esc(s.get("sobre_missao_titulo","Missão"))}">
              </div>
              <div class="form-group">
                <label>Texto</label>
                <textarea name="sobre_missao_texto" style="min-height:100px">{ta(s.get("sobre_missao_texto",""))}</textarea>
              </div>
            </div>

            <div class="form-card" style="background:#111;border-color:rgba(201,168,76,.15);">
              <h3 style="font-size:.85rem;">🔭 Bloco 3 — Visão</h3>
              <div class="form-group" style="margin-bottom:.8rem;">
                <label>Título</label>
                <input type="text" name="sobre_visao_titulo" value="{esc(s.get("sobre_visao_titulo","Visão"))}">
              </div>
              <div class="form-group">
                <label>Texto</label>
                <textarea name="sobre_visao_texto" style="min-height:100px">{ta(s.get("sobre_visao_texto",""))}</textarea>
              </div>
            </div>

            <div class="form-card" style="background:#111;border-color:rgba(201,168,76,.15);">
              <h3 style="font-size:.85rem;">💎 Bloco 4 — Valores <small style="color:#555">(1 por linha = lista)</small></h3>
              <div class="form-group" style="margin-bottom:.8rem;">
                <label>Título</label>
                <input type="text" name="sobre_valores_titulo" value="{esc(s.get("sobre_valores_titulo","Valores"))}">
              </div>
              <div class="form-group">
                <label>Items (1 por linha)</label>
                <textarea name="sobre_valores_texto" style="min-height:100px">{ta(s.get("sobre_valores_texto",""))}</textarea>
              </div>
            </div>

            <div class="form-card" style="background:#111;border-color:rgba(201,168,76,.15);">
              <h3 style="font-size:.85rem;">🏆 Bloco 5 — Objetivos <small style="color:#555">(1 por linha = lista)</small></h3>
              <div class="form-group" style="margin-bottom:.8rem;">
                <label>Título</label>
                <input type="text" name="sobre_objetivos_titulo" value="{esc(s.get("sobre_objetivos_titulo","Objetivos"))}">
              </div>
              <div class="form-group">
                <label>Items (1 por linha)</label>
                <textarea name="sobre_objetivos_texto" style="min-height:100px">{ta(s.get("sobre_objetivos_texto",""))}</textarea>
              </div>
            </div>

            <div class="form-card" style="background:#111;border-color:rgba(201,168,76,.15);">
              <h3 style="font-size:.85rem;">📈 Bloco 6 — Metas <small style="color:#555">(1 por linha = lista)</small></h3>
              <div class="form-group" style="margin-bottom:.8rem;">
                <label>Título</label>
                <input type="text" name="sobre_metas_titulo" value="{esc(s.get("sobre_metas_titulo","Metas"))}">
              </div>
              <div class="form-group">
                <label>Items (1 por linha)</label>
                <textarea name="sobre_metas_texto" style="min-height:100px">{ta(s.get("sobre_metas_texto",""))}</textarea>
              </div>
            </div>

          </div>

          <!-- MAPA -->
          <div class="form-card" style="background:#111;border-color:rgba(201,168,76,.15);margin-top:1.5rem;">
            <h3 style="font-size:.85rem;">🗺️ Mapa (aparece na secção Sobre Nós)</h3>
            <div class="form-grid">
              <div class="form-group">
                <label>Etiqueta / Texto do mapa</label>
                <input type="text" name="mapa_label" value="{esc(s.get("mapa_label","Talatona, Luanda Sul, Angola"))}">
              </div>
              <div class="form-group form-full">
                <label>URL de incorporação Google Maps (src do iframe)</label>
                <input type="text" name="mapa_google_embed" value="{esc(s.get("mapa_google_embed",""))}" placeholder="https://www.google.com/maps/embed?pb=...">
                <small style="color:#555;margin-top:.3rem;">No Google Maps → Partilhar → Incorporar → copiar o URL do src="..."</small>
              </div>
            </div>
          </div>

          <button type="submit" class="btn btn-gold" style="margin-top:1.5rem;">💾 Guardar Página Sobre Nós</button>
        </form>
      </div>
    </div>

    <!-- TAB SENHA -->
    <div id="tab-senha" class="tab-content" data-group="def">
      <div class="form-card" style="max-width:420px;">
        <h3>🔒 Alterar Palavra-Passe</h3>
        <form method="post">
          <input type="hidden" name="section" value="password">
          <div class="form-group" style="margin-bottom:1rem;">
            <label>Palavra-passe Actual</label>
            <input type="password" name="current" required>
          </div>
          <div class="form-group" style="margin-bottom:1rem;">
            <label>Nova Palavra-passe</label>
            <input type="password" name="new" required minlength="4">
          </div>
          <div class="form-group" style="margin-bottom:1rem;">
            <label>Confirmar Nova</label>
            <input type="password" name="confirm" required>
          </div>
          <button type="submit" class="btn btn-gold">🔒 Alterar</button>
        </form>
      </div>
    </div>
    """
    return render("Definições", html, "definicoes")



# ─────────────────────────────────────────────
#  ROTAS — LOG
# ─────────────────────────────────────────────
@app.route("/admin/log")
@login_required
def log_page():
    db = get_db()
    page = int(request.args.get("page",1))
    per_page = 30
    offset = (page-1)*per_page
    total = db.execute("SELECT COUNT(*) FROM activity_log").fetchone()[0]
    logs = db.execute(
        "SELECT * FROM activity_log ORDER BY created_at DESC LIMIT ? OFFSET ?",
        (per_page, offset)
    ).fetchall()
    pages = (total + per_page - 1) // per_page

    html = f"""
    <div class="table-wrap">
      <div class="table-header">
        <h3>📝 Registo de Actividade ({total} entradas)</h3>
        <a href="/admin/log/limpar" class="btn btn-danger btn-sm"
           onclick="return confirm('Limpar todo o registo de actividade?')">🗑 Limpar Log</a>
      </div>
      <div>
    """
    for l in logs:
        html += f"""<div class="log-item">
          <span class="log-time">{l['created_at'][:16]}</span>
          <span class="log-action"><strong style="color:var(--gold)">{l['action']}</strong>
          {(' — ' + l['details']) if l['details'] else ''}</span>
        </div>"""
    if not logs:
        html += '<div class="empty-state"><div class="icon">📝</div><p>Nenhuma actividade registada.</p></div>'
    html += "</div></div>"

    if pages > 1:
        html += '<div class="pagination">'
        for i in range(1, pages+1):
            html += f'<a href="/admin/log?page={i}" class="page-btn {"active" if i==page else ""}">{i}</a>'
        html += '</div>'

    return render("Registo de Actividade", html, "log")

@app.route("/admin/log/limpar")
@login_required
def limpar_log():
    db = get_db()
    db.execute("DELETE FROM activity_log")
    db.commit()
    log_action("LOG LIMPO", "Registo de actividade foi limpo pelo administrador")
    flash("Registo limpo.", "success")
    return redirect(url_for("log_page"))

# ─────────────────────────────────────────────
#  API — PARA O HTML DA LOJA
# ─────────────────────────────────────────────
@app.route("/api/products")
def api_products():
    db = get_db()
    prods = db.execute("SELECT * FROM products WHERE active=1 ORDER BY id").fetchall()
    return jsonify([dict(p) for p in prods])

@app.route("/api/orders", methods=["POST"])
def api_create_order():
    """Recebe encomenda do HTML da loja e guarda na BD."""
    data = request.get_json(force=True)
    if not data:
        return jsonify({"error": "Dados inválidos"}), 400
    db = get_db()
    import random
    ref = str(random.randint(100000, 999999))
    prazo = (datetime.now() + timedelta(hours=48)).strftime("%d/%m/%Y")
    order_id = data.get("id", f"FAT-{str(int(datetime.now().timestamp()))[-6:]}")
    db.execute("""
        INSERT OR IGNORE INTO orders
        (id,client_name,client_tel,client_email,delivery_type,delivery_address,
         municipality,subtotal,delivery_fee,total,payment_ref,payment_deadline,status)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,'pending')
    """, (
        order_id,
        data.get("client",""),
        data.get("tel",""),
        data.get("email",""),
        data.get("delivery","entrega"),
        data.get("address",""),
        data.get("municipality",""),
        data.get("sub",0),
        data.get("fee",0),
        data.get("total",0),
        ref, prazo
    ))
    items = data.get("items",[])
    for item in items:
        db.execute("""
            INSERT INTO order_items (order_id,product_name,product_emoji,quantity,unit_price)
            VALUES (?,?,?,?,?)
        """, (order_id, item.get("name",""), item.get("emoji","📦"),
              item.get("qty",1), item.get("price",0)))
        db.execute("UPDATE products SET stock=stock-? WHERE name=?",
                   (item.get("qty",1), item.get("name","")))
    db.commit()
    log_action("NOVA ENCOMENDA", f"{order_id} — {data.get('client','')} — {fmt_kz(data.get('total',0))}")
    return jsonify({"success": True, "order_id": order_id, "ref": ref, "prazo": prazo})

# ─────────────────────────────────────────────
#  API — CHAT (apoio ao cliente)
# ─────────────────────────────────────────────
@app.route("/api/chat", methods=["POST"])
def api_chat():
    """Responde às mensagens de chat do front-end com respostas automáticas."""
    data = request.get_json(force=True) or {}
    msg = (data.get("message") or "").strip().lower()
    history = data.get("history", [])

    db = get_db()
    s = get_settings()
    store_name = s.get("store_name", "LOJA Online")
    store_phone = s.get("store_phone", "+244 923 000 000")
    store_address = s.get("store_address", "Talatona, Luanda Sul")
    store_email = s.get("store_email", "geral@lojaonline.ao")
    multicaixa_entity = s.get("multicaixa_entity", "11 333")
    d_luanda = s.get("delivery_luanda", "500")
    d_talatona = s.get("delivery_talatona", "800")
    d_viana = s.get("delivery_viana", "1200")
    d_interior = s.get("delivery_interior", "2000")

    # Buscar produtos disponíveis
    prods = db.execute("SELECT name, price, stock FROM products WHERE active=1 AND stock>0 ORDER BY id LIMIT 8").fetchall()
    prod_list = "\n".join(f"• {p['name']} — {fmt_kz(p['price'])} (stock: {p['stock']})" for p in prods)

    # Resposta baseada em palavras-chave
    reply = ""

    if any(w in msg for w in ["produto", "catálogo", "disponív", "artigo", "item", "vender", "vendidos"]):
        if prods:
            reply = f"Aqui estão alguns dos nossos produtos disponíveis:\n\n{prod_list}\n\nVisite a nossa loja para ver o catálogo completo! 🛍️"
        else:
            reply = "Neste momento não há produtos disponíveis em stock. Contacte-nos para mais informações."

    elif any(w in msg for w in ["entrega", "envio", "enviar", "entregar", "domicílio", "domicilio"]):
        reply = (f"🚚 As nossas taxas de entrega são:\n\n"
                 f"• Luanda Centro — {fmt_kz(d_luanda)}\n"
                 f"• Talatona / Miramar — {fmt_kz(d_talatona)}\n"
                 f"• Viana / Cacuaco — {fmt_kz(d_viana)}\n"
                 f"• Interior / Outras — {fmt_kz(d_interior)}\n\n"
                 f"Também pode levantar gratuitamente na nossa loja em {store_address}. ✅")

    elif any(w in msg for w in ["pagar", "pagamento", "multicaixa", "referência", "referencia", "entidade"]):
        reply = (f"💳 Aceitamos pagamento por Multicaixa Express:\n\n"
                 f"• Entidade: {multicaixa_entity}\n"
                 f"• A referência é gerada automaticamente após confirmação da encomenda\n"
                 f"• Prazo de pagamento: 48 horas\n\n"
                 f"Após o pagamento, a encomenda é confirmada manualmente pelo administrador.")

    elif any(w in msg for w in ["horário", "horario", "hora", "aberto", "abre", "fecha", "funcionamento"]):
        reply = ("🕐 O nosso horário de funcionamento:\n\n"
                 "• Segunda a Sexta: 08h00 – 17h00\n"
                 "• Sábado: 09h00 – 13h00\n"
                 "• Domingo: Encerrado\n\n"
                 "Pode efectuar encomendas online 24h por dia! 🌐")

    elif any(w in msg for w in ["contacto", "telefone", "email", "endereço", "morada", "localiza", "onde"]):
        reply = (f"📞 Os nossos contactos:\n\n"
                 f"• Telefone: {store_phone}\n"
                 f"• Email: {store_email}\n"
                 f"• Morada: {store_address}\n\n"
                 f"Também estamos no WhatsApp! Pode enviar mensagem para {store_phone}.")

    elif any(w in msg for w in ["encomend", "pedido", "compra", "como comprar", "como fazer"]):
        reply = ("🛒 Como fazer uma encomenda:\n\n"
                 "1. Vá à secção **Loja** e escolha os produtos\n"
                 "2. Adicione ao carrinho\n"
                 "3. Clique em **Finalizar Compra**\n"
                 "4. Preencha os seus dados e escolha o tipo de entrega\n"
                 "5. Confirme a encomenda e pague via Multicaixa\n\n"
                 "Sem necessidade de cadastro! 🎉")

    elif any(w in msg for w in ["stock", "disponível", "disponivel", "esgotado", "tem"]):
        reply = f"Temos actualmente {len(prods)} produto(s) em stock. Visite a nossa loja para ver todos os detalhes e disponibilidades."

    elif any(w in msg for w in ["olá", "ola", "bom dia", "boa tarde", "boa noite", "hi", "hello", "hey"]):
        reply = (f"Olá! 👋 Bem-vindo à {store_name}!\n\n"
                 f"Posso ajudá-lo com:\n"
                 f"• 📦 Informações sobre produtos\n"
                 f"• 🚚 Taxas e prazos de entrega\n"
                 f"• 💳 Métodos de pagamento\n"
                 f"• 🕐 Horário de funcionamento\n\n"
                 f"O que deseja saber?")

    elif any(w in msg for w in ["obrigado", "obrigada", "valeu", "thanks", "thank you"]):
        reply = "De nada! 😊 Estamos sempre aqui para ajudar. Tem mais alguma questão?"

    elif any(w in msg for w in ["preço", "preco", "quanto", "custa", "valor"]):
        if prods:
            min_price = min(p['price'] for p in prods)
            max_price = max(p['price'] for p in prods)
            reply = (f"💰 Os nossos preços variam entre {fmt_kz(min_price)} e {fmt_kz(max_price)}.\n\n"
                     f"Visite a nossa loja para ver os preços de cada produto. Temos produtos para todos os orçamentos! 🛍️")
        else:
            reply = "Visite a nossa loja para ver os preços actualizados de todos os produtos."

    else:
        # Resposta genérica
        reply = (f"Obrigado pela sua mensagem! 😊\n\n"
                 f"Para um atendimento mais rápido, contacte-nos directamente:\n\n"
                 f"📞 {store_phone}\n"
                 f"✉️ {store_email}\n\n"
                 f"Ou explore as opções abaixo para respostas rápidas sobre entregas, pagamentos e produtos.")

    return jsonify({"reply": reply})


# ─────────────────────────────────────────────
#  API — CONFIGURAÇÕES PÚBLICAS (para o front-end)
# ─────────────────────────────────────────────
@app.route("/api/settings")
def api_settings():
    """Devolve configurações públicas da loja para o front-end."""
    s = get_settings()
    public_keys = [
        'store_name', 'store_email', 'store_phone', 'store_whatsapp',
        'store_address', 'store_instagram', 'store_facebook',
        'store_hours_week', 'store_hours_sat', 'store_hours_sun',
        'multicaixa_entity', 'delivery_luanda', 'delivery_talatona',
        'delivery_viana', 'delivery_interior',
        'sobre_historia_titulo', 'sobre_historia_texto',
        'sobre_missao_titulo', 'sobre_missao_texto',
        'sobre_visao_titulo', 'sobre_visao_texto',
        'sobre_valores_titulo', 'sobre_valores_texto',
        'sobre_objetivos_titulo', 'sobre_objetivos_texto',
        'sobre_metas_titulo', 'sobre_metas_texto',
        'mapa_google_embed', 'mapa_label',
    ]
    return jsonify({k: s.get(k, '') for k in public_keys})


# ─────────────────────────────────────────────
#  SERVIR loja.html
# ─────────────────────────────────────────────
@app.route("/loja")
@app.route("/loja.html")
def loja_html():
    import os
    loja_path = os.path.join(os.path.dirname(__file__), 'loja.html')
    if os.path.exists(loja_path):
        with open(loja_path, 'r', encoding='utf-8') as f:
            return f.read(), 200, {'Content-Type': 'text/html; charset=utf-8'}
    return "Ficheiro loja.html não encontrado.", 404


# Redirecionar / para /admin/
@app.route("/")
def index():
    if session.get('admin_logged_in'):
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

# ─────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────
if __name__ == "__main__":
    init_db()
    print("=" * 55)
    print("  🏪  LOJA Online — Painel de Administração Python")
    print("=" * 55)
    print(f"  🌐  URL:  http://localhost:5000/admin")
    print(f"  👤  User: admin")
    print(f"  🔑  Pass: 1234")
    print("=" * 55)
    app.run(debug=True, host="0.0.0.0", port=5000)
