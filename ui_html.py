# -*- coding: utf-8 -*-
"""Página de la interfaz (HTML + CSS + JS en un solo texto)."""

HTML = r"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Clips de directo</title>
<style>
:root{--bg:#0b0c10;--panel:#14161e;--panel2:#1b1e29;--line:#292e3d;--txt:#f1f3f9;--mut:#8d94aa;
--acc:#7c5cff;--acc2:#a78bfa;--ok:#35d07f;--bad:#ff5d73;--hl:#b6f23a}
*{box-sizing:border-box}
html,body{margin:0;height:100%;background:var(--bg);color:var(--txt);font:14px/1.45 system-ui,"Segoe UI",Roboto,sans-serif}
body{background:radial-gradient(1100px 520px at 50% -130px,#2c2458 0,transparent 70%),var(--bg)}
button{font:inherit;color:inherit;cursor:pointer;border:0;background:var(--panel2);padding:8px 14px;border-radius:10px;transition:transform .12s ease,filter .15s ease,background .15s ease}
button:hover:not(:disabled){filter:brightness(1.18);transform:translateY(-1px)}
button:active:not(:disabled){transform:translateY(0)}
button.primary{background:#fff;color:#111;font-weight:700}
button.accent{background:var(--acc);color:#fff;font-weight:600;box-shadow:0 4px 18px rgba(124,92,255,.32)}
button:disabled{opacity:.42;cursor:default}
input,select,textarea{font:inherit;color:inherit;background:var(--panel2);border:1px solid var(--line);border-radius:10px;padding:8px 10px;outline:none}
input:focus,select:focus,textarea:focus{border-color:var(--acc)}
.hidden{display:none!important}
header{display:flex;align-items:center;gap:10px;padding:14px 24px;border-bottom:1px solid rgba(255,255,255,.04)}
header .logo{font-weight:800;font-size:17px;letter-spacing:.2px}
header .logo i{color:var(--acc2);font-style:normal}
.wrap{max-width:1200px;margin:0 auto;padding:0 24px 64px}

/* inicio */
.hero{text-align:center;padding:44px 0 10px}
.hero h1{font-size:34px;margin:0 0 8px;letter-spacing:-.5px}
.hero p{color:var(--mut);margin:0 0 28px}
.pill{display:flex;align-items:center;gap:8px;max-width:780px;margin:0 auto;background:var(--panel);border:1px solid var(--line);border-radius:999px;padding:8px 8px 8px 20px;box-shadow:0 12px 32px rgba(0,0,0,.35)}
.pill input{flex:1;background:transparent;border:0;font-size:15px;padding:8px 4px}
.pill .primary{border-radius:999px;padding:12px 22px;background:#fff;color:#111}
.opts{max-width:780px;margin:18px auto 0;text-align:left}
.opts summary{cursor:pointer;color:var(--mut);text-align:center;list-style:none;padding:6px}
.opts summary:hover{color:var(--txt)}
.optbox{margin-top:12px;background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:18px;display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:16px}
.optbox label{display:block;color:var(--mut);font-size:12px;margin-bottom:5px}
.optbox input,.optbox select,.optbox textarea{width:100%}
.seg{display:flex;gap:6px}
.seg button{flex:1;padding:8px 6px;font-size:13px;background:var(--panel2);border:1px solid transparent}
.seg button.on{border-color:var(--acc);background:#2a2550;color:#fff}
.row2{display:flex;gap:8px}
.prog{max-width:780px;margin:26px auto 0;background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:18px;text-align:left}
.bar{height:8px;background:var(--panel2);border-radius:8px;overflow:hidden;margin:10px 0}
.bar div{height:100%;width:0;background:linear-gradient(90deg,var(--acc),var(--acc2));transition:width .35s ease}
.prog .step{font-weight:600}
.prog .logl{color:var(--mut);font-size:12.5px;white-space:pre-wrap;max-height:110px;overflow:hidden}
.err{max-width:780px;margin:18px auto 0;background:#2a1519;border:1px solid #6b2a35;color:#ffb4bf;border-radius:14px;padding:14px;white-space:pre-wrap;text-align:left}

/* resultados */
.bar2{display:flex;align-items:center;gap:10px;margin:14px 0 20px;flex-wrap:wrap}
.bar2 h2{margin:0;font-size:21px;flex:1}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:18px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:16px;overflow:hidden;transition:border-color .18s ease,transform .18s ease}
.card:hover{border-color:#3d445a;transform:translateY(-2px)}
.card.off{opacity:.52}
.vwrap{position:relative;aspect-ratio:9/16;background:#000}
.vwrap video{width:100%;height:100%;object-fit:cover;display:block}
.spin{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;background:#000a;color:var(--mut)}
.spin:after{content:"";width:24px;height:24px;border:3px solid #fff3;border-top-color:var(--acc2);border-radius:50%;animation:r 1s linear infinite;margin-left:10px}
@keyframes r{to{transform:rotate(360deg)}}
.score{position:absolute;left:10px;bottom:10px;background:#000c;border:1px solid #fff2;border-radius:10px;padding:4px 9px;text-align:center;line-height:1.1}
.score small{display:block;font-size:9px;color:var(--mut);letter-spacing:1px}
.score b{font-size:19px;color:var(--hl)}
.chk{position:absolute;left:10px;top:10px}
.chk input{width:20px;height:20px;accent-color:var(--acc)}
.meta{display:flex;align-items:center;gap:6px;padding:10px 12px}
.meta .t{flex:1;color:var(--mut);font-size:12.5px}
.ib{padding:6px 8px;border-radius:8px;background:var(--panel2)}
.ib.on-up{background:#17432e;box-shadow:0 0 0 1px rgba(53,208,127,.4)}
.ib.on-down{background:#4a1c25;box-shadow:0 0 0 1px rgba(255,93,115,.4)}
.empty{color:var(--mut);text-align:center;padding:60px 0}
.toast{position:fixed;left:50%;bottom:26px;transform:translateX(-50%);background:#fff;color:#111;padding:12px 18px;border-radius:12px;box-shadow:0 8px 30px #000a;z-index:50;display:flex;gap:12px;align-items:center;font-weight:500}

/* editor */
#editor{position:fixed;inset:0;background:var(--bg);z-index:20;display:grid;grid-template-columns:320px 1fr 300px;grid-template-rows:56px 1fr 170px}
#editor .top{grid-column:1/4;display:flex;align-items:center;gap:10px;padding:0 16px;border-bottom:1px solid var(--line);background:var(--panel)}
#editor .top h3{margin:0;font-size:15px;flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.navbtn{padding:6px 11px;font-size:12.5px;background:var(--panel2);border:1px solid var(--line)}
.autonext{font-size:12px;color:var(--mut);display:flex;align-items:center;gap:5px;cursor:pointer;user-select:none;padding:0 4px}
.tpanel{overflow:auto;padding:16px;border-right:1px solid var(--line);font-size:14.5px;line-height:2;background:#101218}
.tpanel .hint{font-size:11.5px;color:var(--mut);line-height:1.45;margin-bottom:12px}
.tpanel .w.uncertain {
    color: #ff9f43;
    text-decoration: underline wavy;
    text-decoration-color: #ff9f43;
}
.w{padding:2px 4px;border-radius:5px;cursor:pointer;color:#d6dae6;display:inline-block}
.w:hover{background:#ffffff14}
.w.out{opacity:.32}
.w.re{color:var(--hl);font-weight:600}
.w.cur{background:var(--acc);color:#fff}
.w-edit{width:110px;padding:2px 6px;font-size:13.5px;border-radius:6px;background:#24293a;border:1px solid var(--acc2);color:#fff}
.stage{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;min-height:0;padding:14px;position:relative}
.vframe{position:relative;height:100%;max-height:calc(100vh - 56px - 170px - 68px);aspect-ratio:9/16}
.vframe video{width:100%;height:100%;object-fit:cover;background:#000;border-radius:14px;box-shadow:0 14px 36px rgba(0,0,0,.5)}
.vbadge{position:absolute;top:10px;right:10px;background:rgba(15,17,24,.85);border:1px solid var(--line);color:var(--acc2);font-size:11.5px;padding:4px 9px;border-radius:999px;pointer-events:none}
.ctrl{display:flex;gap:12px;align-items:center;color:var(--mut)}
.rpanel{overflow:auto;padding:16px;border-left:1px solid var(--line);background:#101218}
.rpanel h4{margin:16px 0 8px;font-size:11.5px;color:var(--mut);text-transform:uppercase;letter-spacing:1px}
.rpanel h4:first-child{margin-top:0}
.pre{display:flex;flex-direction:column;gap:6px}
.pre button{text-align:left;border:1px solid transparent}
.pre button.on{border-color:var(--acc);background:#2a2550;color:#fff}
.tl{grid-column:1/4;border-top:1px solid var(--line);padding:10px 18px;background:var(--panel)}
.tl canvas{width:100%;height:106px;display:block;border-radius:10px;background:#0e1016;cursor:col-resize;border:1px solid var(--line)}
.tl .lab{display:flex;justify-content:space-between;color:var(--mut);font-size:12px;margin-top:6px}
.tl .upd{color:var(--acc2)}
input[type=range]{width:100%;accent-color:var(--acc);padding:0}

header .ghost{margin-left:auto;background:transparent;border:1px solid var(--line);color:var(--mut);font-size:13px}
header #tpl_btn{margin-left:auto}
header #dtl_btn{margin-left:8px}
#tplmod .tpm{width:min(760px,94vw);max-height:90vh;overflow:auto}
.tpgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px;margin-top:8px}
.tpgrid>div{background:var(--panel2);border-radius:12px;padding:12px;display:flex;flex-direction:column;gap:8px}
.tpgrid label{font-size:12.5px;color:var(--mut);display:flex;flex-direction:column;gap:4px}
.tpgrid label.chkl{flex-direction:row;align-items:center;gap:8px;color:var(--txt);font-size:13.5px}
.tpgrid img{max-width:100%;max-height:70px;object-fit:contain;background:repeating-conic-gradient(#2a2e3a 0 25%,#1d2029 0 50%) 0 0/14px 14px;border-radius:8px}
.tpgrid .st{font-size:12px;color:var(--mut)}
header .ghost.on{border-color:var(--acc);color:var(--txt);background:#2a2550}
#dtl{position:fixed;left:0;right:0;bottom:0;height:42vh;background:#090a0e;border-top:1px solid var(--acc);z-index:60;display:flex;flex-direction:column}
#dtl .bar3{display:flex;align-items:center;gap:14px;padding:8px 14px;border-bottom:1px solid var(--line);font-size:12.5px;flex-wrap:wrap}
#dtl .bar3 .sp{flex:1}
#dtl .bar3 label{color:var(--mut);display:flex;align-items:center;gap:5px;cursor:pointer}
#dtl .bar3 button{padding:4px 10px;font-size:12px}
.chip{background:var(--panel2);border-radius:999px;padding:2px 10px;color:var(--mut)}
.chip.run{background:#2a2550;color:#cbbcff}
#dlog{flex:1;overflow:auto;padding:8px 14px;font:12px/1.55 ui-monospace,Consolas,"Cascadia Mono",monospace}
.ln{display:flex;gap:10px;white-space:pre-wrap;word-break:break-word}
.ln .ts{color:#59607a;min-width:52px;text-align:right;flex:none}
.ln.debug .m{color:#8089a3}.ln.info .m{color:#e8ebf5}.ln.warn .m{color:#ffcb6b}.ln.error .m{color:#ff6b81}
#dlog.nodebug .ln.debug{display:none}
body.dtl-open .wrap{padding-bottom:46vh}
body.dtl-open #editor{bottom:42vh}
body.dtl-open .toast{bottom:calc(42vh + 20px)}
.hintbtn{background:transparent;border:1px dashed var(--line);color:var(--mut);font-size:12px;margin-top:8px}
.fmr{display:flex;flex-direction:column;gap:2px;margin:7px 0;font-size:12px;color:var(--mut)}
.fmr.chkrow{flex-direction:row;align-items:center;justify-content:space-between}
#fm_wrap button{width:100%;margin-top:6px;font-size:12.5px;padding:7px 10px}
#boxmod,#tplmod{position:fixed;inset:0;background:#000d;z-index:70;display:flex;align-items:center;justify-content:center}
#boxmod .bm,#tplmod .bm{background:var(--panel);padding:18px;border-radius:16px;max-width:92vw;border:1px solid var(--line)}
#boxmod h3,#tplmod h3{margin:0 0 6px}
#boxmod .hint,#tplmod .hint{color:var(--mut);font-size:12.5px;margin:0 0 10px}
.bmwrap{position:relative;display:inline-block;line-height:0}
.bmwrap img{max-width:80vw;max-height:58vh;display:block;border-radius:8px}
.bmwrap canvas{position:absolute;left:0;top:0;width:100%;height:100%;cursor:crosshair}
.bmbtn{display:flex;gap:10px;align-items:center;margin-top:12px}
.bmbtn span{flex:1;color:var(--mut);font-size:12.5px}
#r_votes{cursor:help}
</style>
</head>
<body>
<header><div class="logo">▶ Clips<i>de directo</i></div><button id="tpl_btn" class="ghost">🎨 Plantilla</button><button id="dtl_btn" class="ghost">🛠 Detalles avanzados</button></header>

<div class="wrap" id="home">
  <div class="hero">
    <h1>Convierte tus directos en clips verticales</h1>
    <p>Pega el link de un VOD de Twitch o elige una grabación. Detecta reacción, tono y remates listos para TikTok y Shorts.</p>
    <div class="pill">
      <span>🔗</span>
      <input id="src" placeholder="Link de Twitch (directo o clip) o ruta de un archivo…" autocomplete="off">
      <button id="browse" title="Elegir archivo">📁 Archivo</button>
      <button id="go" class="primary">Obtener clips</button>
    </div>
    <details class="opts">
      <summary>⚙ Opciones</summary>
      <div class="optbox">
        <div><label>Cantidad de clips</label><input id="o_top" type="number" min="1" max="40" value="8"></div>
        <div><label>Segundos antes / después del momento</label>
          <div class="row2"><input id="o_pre" type="number" min="2" max="60" value="15"><input id="o_post" type="number" min="2" max="60" value="25"></div></div>
        <div><label>Formato vertical</label>
          <div class="seg" id="o_layout"><button data-v="avatar" class="on">Avatar + juego</button><button data-v="blur">Borroso</button><button data-v="center">Centro</button></div></div>
        <div><label>Subtítulos</label>
          <div class="seg" id="o_subs"><button data-v="burn" class="on">Quemados</button><button data-v="srt">Solo .srt</button><button data-v="none">Ninguno</button></div></div>
        <div><label>Estilo de subtítulos</label><select id="o_caption"></select></div>
        <div><label>Calidad de Whisper</label>
          <select id="o_model">
  <option>tiny</option>
  <option>base</option>
  <option>small</option>
  <option>medium</option>
  <option>large-v3</option>
  <option value="large-v3-turbo" selected>large-v3-turbo (recomendado)</option>
</select>
<div>
  <label>Vocabulario personalizado</label>
  <textarea id="o_vocab" rows="4"
    placeholder="Ejemplo: Kenshi, Beep, Hivers, Shek, Cat-Lon..."></textarea>
  <small>Escribe nombres y términos separados por comas o líneas.</small>
</div>
</div>
        <div><label>Whisper usa</label><select id="o_device"><option value="auto">Automático</option><option value="cuda">GPU</option><option value="cpu">CPU</option></select></div>
        <div><label>Carpeta de salida</label><input id="o_out" placeholder="Videos\clips"></div>
        <div><label>Exportar con la GPU (NVENC)</label><select id="o_nvenc"><option value="1">Sí</option><option value="0">No</option></select></div>
      </div>
    </details>
    <div id="prog" class="prog hidden">
      <div class="step" id="p_step">Preparando…</div>
      <div class="bar"><div id="p_bar"></div></div>
      <div class="logl" id="p_log"></div>
      <button class="hintbtn" id="p_more">🛠 Ver exactamente qué está haciendo</button>
    </div>
    <div id="err" class="err hidden"></div>
  </div>
</div>

<div class="wrap hidden" id="results">
  <div class="bar2">
    <h2 id="r_title">Clips</h2>
    <span id="r_votes" class="chip" title="Cada 👍/👎 se guarda en tu PC y ayuda a ordenar mejor los próximos videos."></span>
    <button id="r_learn" class="hidden">🧠 Aprender de mis votos</button>
    <button id="r_new">+ Nuevo video</button>
    <button id="r_open" class="hidden">📂 Abrir carpeta</button>
    <button id="r_export" class="accent">Exportar seleccionados</button>
  </div>
  <div class="grid" id="grid"></div>
</div>

<div id="editor" class="hidden">
  <div class="top">
    <button id="e_back">← Volver</button>
    <button id="e_prev" class="navbtn" title="Clip anterior (←)">← Anterior</button>
    <button id="e_next" class="navbtn" title="Siguiente clip (→)">Siguiente →</button>
    <h3 id="e_title"></h3>
    <label class="autonext" title="Pasar automáticamente al siguiente clip al votar"><input type="checkbox" id="e_autonext"> Auto-siguiente</label>
    <button class="ib" id="e_up" title="Me gustó este momento">👍</button>
    <button class="ib" id="e_down" title="No me gustó">👎</button>
  </div>
  <div class="tpanel" id="e_words"></div>
  <div class="stage">
    <div class="vframe">
      <video id="e_vid" playsinline></video>
      <div id="e_badge" class="vbadge hidden">Renderizando…</div>
    </div>
    <div class="ctrl"><button id="e_play">▶ Reproducir</button><span id="e_time">0:00 / 0:00</span><span class="upd" id="e_upd"></span></div>
  </div>
  <div class="rpanel">
    <h4>Formato</h4>
    <div class="seg" id="e_layout"><button data-v="avatar">Avatar</button><button data-v="blur">Borroso</button><button data-v="center">Centro</button></div>
    <h4>Subtítulos</h4>
    <div class="seg" id="e_burn"><button data-v="1">Quemados</button><button data-v="0">Solo .srt</button></div>
    <h4>Estilo</h4>
    <div class="pre" id="e_presets"></div>
    <h4>Tamaño</h4>
    <div class="seg" id="e_size"><button data-v="S">Chico</button><button data-v="M">Medio</button><button data-v="L">Grande</button></div>
    <h4>Altura del texto</h4>
    <input type="range" id="e_bottom" min="120" max="1100" step="10" value="440">
    <button id="e_bauto" style="margin-top:6px;width:100%">Posición automática</button>
    <h4>Plantilla de este clip</h4>
    <div id="tp_wrap">
      <div class="fmr chkrow"><span>Subtítulos bajo el avatar</span><input type="checkbox" id="t_under"></div>
      <div class="fmr chkrow"><span>Palabras de reacción en color</span><input type="checkbox" id="t_color"></div>
      <div class="fmr chkrow"><span>Banner de redes</span><input type="checkbox" id="t_banner"></div>
      <div class="fmr chkrow"><span>Tarjeta final al exportar</span><input type="checkbox" id="t_card"></div>
    </div>
    <h4>Formato avanzado</h4>
    <div id="fm_wrap">
      <div class="fmr chkrow" data-for="avatar"><span>Mostrar cámara</span><input type="checkbox" id="f_cam_show"></div>
      <div class="fmr" data-for="avatar"><span>Cámara · tamaño</span><input type="range" id="f_cam_w" min="300" max="1080" step="10"></div>
      <div class="fmr" data-for="avatar"><span>Cámara · altura</span><input type="range" id="f_cam_y" min="0" max="900" step="10"></div>
      <div class="fmr" data-for="avatar"><span>Juego · tamaño</span><input type="range" id="f_game_s" min="600" max="1080" step="10"></div>
      <div class="fmr" data-for="avatar"><span>Juego · altura</span><input type="range" id="f_game_y" min="200" max="1100" step="10"></div>
      <div class="fmr" data-for="avatar"><span>Juego · zoom</span><input type="range" id="f_game_zoom" min="1" max="2.5" step="0.05"></div>
      <div class="fmr" data-for="avatar center"><span>Juego · mover ◀ ▶</span><input type="range" id="f_game_pan" min="-600" max="600" step="10"></div>
      <div class="fmr" data-for="avatar blur"><span>Fondo · oscuridad</span><input type="range" id="f_bg_dim" min="0" max="0.7" step="0.05"></div>
      <button id="f_box">🎯 Elegir zona de la cámara…</button>
      <button id="f_reset">Restablecer medidas</button>
      <button id="f_def">Guardar como formato por defecto</button>
      <button id="f_all">Aplicar a todos los clips</button>
    </div>
  </div>
  <div class="tl">
    <canvas id="e_tl" width="1400" height="106"></canvas>
    <div class="lab"><span id="e_l0"></span><span id="e_lmid"></span><span id="e_l1"></span></div>
  </div>
</div>

<div id="tplmod" class="hidden"><div class="bm tpm">
  <h3>Plantilla de edición</h3>
  <p class="hint">Se aplica a los clips nuevos. En el editor puedes cambiarla clip por clip.</p>
  <div class="tpgrid">
    <div>
      <b>Subtítulos</b>
      <label>Posición<select id="g_subs"><option value="avatar">Bajo el avatar</option><option value="bottom">Abajo</option></select></label>
      <label class="chkl"><input type="checkbox" id="g_color"> Resaltar palabras de reacción en color</label>
      <span class="st">Verde para las de reacciones.txt; rojo si la línea empieza con !</span>
    </div>
    <div>
      <label class="chkl"><input type="checkbox" id="g_banner"> <b>Banner de redes</b></label>
      <img id="g_banner_img" alt="" class="hidden">
      <span class="st" id="g_banner_txt"></span>
      <button id="g_banner_pick">Elegir imagen…</button>
      <label>Ancho <input type="range" id="g_bw" min="30" max="100" step="1"></label>
      <label>Distancia al borde de abajo <input type="range" id="g_bb" min="0" max="700" step="10"></label>
    </div>
    <div>
      <label class="chkl"><input type="checkbox" id="g_card"> <b>Tarjeta final</b></label>
      <span class="st" id="g_card_txt"></span>
      <button id="g_card_pick">Elegir video…</button>
      <span class="st">Se pega al final de cada clip exportado (no sale en la vista previa).</span>
    </div>
  </div>
  <div class="bmbtn"><span id="g_msg"></span><button id="g_close">Cerrar</button><button id="g_save">Guardar</button><button id="g_all" class="accent">Guardar y aplicar a todos los clips</button></div>
</div></div>
<div id="boxmod" class="hidden"><div class="bm">
  <h3>Elige la zona de tu cámara o avatar</h3>
  <p class="hint">Arrastra sobre la imagen para dibujar un rectángulo alrededor de tu cámara/avatar.</p>
  <div class="bmwrap"><img id="bm_img" alt=""><canvas id="bm_cv"></canvas></div>
  <div class="bmbtn"><span id="bm_txt"></span><button id="bm_cancel">Cancelar</button><button id="bm_ok" class="accent">Guardar zona</button></div>
</div></div>

<div id="dtl" class="hidden">
  <div class="bar3">
    <b>Detalles avanzados</b>
    <span id="d_state" class="chip">Inactivo</span>
    <span id="d_time" class="chip">0:00</span>
    <label><input type="checkbox" id="d_dbg" checked> Mensajes técnicos</label>
    <label><input type="checkbox" id="d_follow" checked> Seguir al final</label>
    <span class="sp"></span>
    <button id="d_copy">Copiar todo</button><button id="d_clear">Limpiar vista</button><button id="d_close">✕</button>
  </div>
  <div id="dlog"></div>
</div>
<div id="toast" class="toast hidden"></div>

<script>
const $ = s => document.querySelector(s);
const api = async (p, body) => {
  const r = await fetch(p, body === undefined ? {} : {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)});
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.error || ("Error " + r.status));
  return j;
};
const fmt = s => { s = Math.max(0, Math.floor(s)); const h = Math.floor(s/3600), m = Math.floor(s%3600/60), x = s%60;
  return (h ? h + ":" + String(m).padStart(2,"0") : m) + ":" + String(x).padStart(2,"0"); };
const norm = t => t.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]/g, "");
let ST = null, view = "home", editing = null, E = null, pending = null, pendingPayload = null;
let opts = {layout: "avatar", subs: "burn"};

try { Object.assign(opts, JSON.parse(localStorage.getItem("clipper_opts") || "{}")); } catch (e) {}
try { if ($("#e_autonext")) $("#e_autonext").checked = localStorage.getItem("clipper_autonext") === "1"; } catch (e) {}
$("#e_autonext").onchange = () => { try { localStorage.setItem("clipper_autonext", $("#e_autonext").checked ? "1" : "0"); } catch (e) {} };

function segSet(id, val, onchange) {
  const el = $(id);
  el.querySelectorAll("button").forEach(b => {
    b.classList.toggle("on", b.dataset.v === String(val));
    b.onclick = () => { el.querySelectorAll("button").forEach(x => x.classList.toggle("on", x === b)); onchange && onchange(b.dataset.v); };
  });
}
function saveOpts() { try { localStorage.setItem("clipper_opts", JSON.stringify(opts)); } catch (e) {} }
function initOpts() {
  ["top","pre","post","model","device","out","nvenc","vocab"].forEach(k => { if (opts[k] !== undefined) $("#o_" + k).value = opts[k]; });
  segSet("#o_layout", opts.layout, v => { opts.layout = v; saveOpts(); });
  segSet("#o_subs", opts.subs, v => { opts.subs = v; saveOpts(); });
}
function readOpts() {
  ["top","pre","post","model","device","out","nvenc","caption","vocab"].forEach(k => { const e = $("#o_" + k); if (e) opts[k] = e.value; });
  saveOpts();
  return {
  source: $("#src").value,
  top: +opts.top || 8,
  pre: +opts.pre || 15,
  post: +opts.post || 25,
  layout: opts.layout,
  subs: opts.subs,
  caption: opts.caption || "clasico",
  model: opts.model || "large-v3-turbo",
  device: opts.device || "auto",
  vocab: opts.vocab || "",
  outdir: opts.out || ""
};
}

$("#browse").onclick = async () => { try { const r = await api("/api/browse", {}); if (r.path) $("#src").value = r.path; } catch (e) { showErr(e.message); } };
$("#go").onclick = async () => {
  if (!$("#src").value.trim()) { showErr("Pega un link de Twitch o elige un archivo."); return; }
  hideErr();
  try { await api("/api/start", readOpts()); $("#prog").classList.remove("hidden"); $("#go").disabled = true; }
  catch (e) { showErr(e.message); }
};
$("#src").addEventListener("keydown", e => { if (e.key === "Enter") $("#go").click(); });
function showErr(m) { const e = $("#err"); e.textContent = m; e.classList.remove("hidden"); }
function hideErr() { $("#err").classList.add("hidden"); }

async function poll() {
  let s;
  try { s = await api("/api/state"); } catch (e) { return; }
  ST = s;
  if (!$("#o_caption").options.length) {
    Object.entries(s.presets).forEach(([k, v]) => { const o = document.createElement("option"); o.value = k; o.textContent = v; $("#o_caption").appendChild(o); });
    if (opts.caption) $("#o_caption").value = opts.caption;
    buildPresets();
  }
  if (s.status === "running") {
    $("#prog").classList.remove("hidden"); $("#go").disabled = true;
    $("#p_step").textContent = s.step || "Trabajando…";
    $("#p_bar").style.width = Math.round(s.progress * 100) + "%";
    $("#p_log").textContent = s.log.join("\n");
    setView("home");
  } else {
    $("#go").disabled = false;
    if (s.status === "error") { $("#prog").classList.add("hidden"); showErr(s.error || "Algo falló."); setView("home"); }
    paintVotes(s);
    if (s.status === "done") { $("#prog").classList.add("hidden"); if (view === "home" && !window.__dismissed) setView("results"); renderGrid(s); }
  }
  if (editing) syncEditor(s);
}
function setView(v) {
  view = v;
  $("#home").classList.toggle("hidden", v !== "home");
  $("#results").classList.toggle("hidden", v !== "results");
}
$("#r_new").onclick = () => { window.__dismissed = true; setView("home"); };

function renderGrid(s) {
  $("#r_title").textContent = (s.info && s.info.title ? s.info.title + " · " : "") + s.cands.length + " clips";
  const grid = $("#grid");
  if (!s.cands.length) { grid.innerHTML = '<div class="empty">No encontré momentos.</div>'; return; }
  const ids = new Set(s.cands.map(c => c.id));
  [...grid.children].forEach(ch => { if (!ids.has(ch.dataset.id)) ch.remove(); });
  s.cands.forEach(c => {
    let el = grid.querySelector('[data-id="' + c.id + '"]');
    if (!el) {
      el = document.createElement("div"); el.className = "card"; el.dataset.id = c.id;
      el.innerHTML = '<div class="vwrap"><video muted loop playsinline preload="metadata"></video><div class="spin">Renderizando</div>' +
        '<label class="chk"><input type="checkbox"></label><div class="score"><small>SCORE</small><b></b></div></div>' +
        '<div class="meta"><span class="t"></span><button class="ib up" title="Me gustó">👍</button><button class="ib down" title="No me gustó">👎</button><button class="ed">Editar</button></div>';
      const v = el.querySelector("video");
      el.querySelector(".vwrap").onmouseenter = () => { try { v.play(); } catch (e) {} };
      el.querySelector(".vwrap").onmouseleave = () => { try { v.pause(); v.currentTime = 0; } catch (e) {} };
      el.querySelector(".chk input").onchange = ev => api("/api/select", {id: c.id, selected: ev.target.checked}).then(updCount);
      el.querySelector(".up").onclick = () => rate(c.id, "up");
      el.querySelector(".down").onclick = () => rate(c.id, "down");
      el.querySelector(".ed").onclick = () => openEditor(c.id);
      grid.appendChild(el);
    }
    const v = el.querySelector("video");
    if (c.preview && v.dataset.p !== c.preview + "_" + c.rev) { v.dataset.p = c.preview + "_" + c.rev; v.src = "/media/" + c.preview + "?v=" + c.rev; }
    el.querySelector(".spin").classList.toggle("hidden", !c.rendering && !!c.preview);
    el.querySelector(".score b").textContent = c.score100;
    el.querySelector(".t").textContent = c.label;
    const chk = el.querySelector(".chk input"); if (chk.checked !== c.selected) chk.checked = c.selected;
    el.classList.toggle("off", !c.selected);
    el.querySelector(".up").classList.toggle("on-up", c.rating === "up");
    el.querySelector(".down").classList.toggle("on-down", c.rating === "down");
  });
  updCount();
}
function updCount() { if (!ST) return; const n = ST.cands.filter(c => c.selected).length; $("#r_export").textContent = "Exportar seleccionados"; $("#r_export").dataset.n = n; }
async function rate(id, r) {
  if (!ST) return;
  const c = ST.cands.find(x => x.id === id); if (!c) return;
  const nr = c.rating === r ? "" : r;
  c.rating = nr; await api("/api/rate", {id, rating: nr}); renderGrid(ST); if (editing === id) paintRate();
}
$("#r_export").onclick = async () => {
  const b = $("#r_export"); b.disabled = true; b.textContent = "Exportando…";
  try {
    const r = await api("/api/export", {nvenc: $("#o_nvenc").value === "1"});
    toast(r.files.length + " clips guardados en " + r.outdir); $("#r_open").classList.remove("hidden");
  } catch (e) { toast("Error al exportar: " + e.message); }
  b.disabled = false; updCount();
};
$("#r_open").onclick = () => api("/api/openfolder", {});
function toast(msg) {
  const t = $("#toast"); t.textContent = msg; t.classList.remove("hidden");
  clearTimeout(toast._tm); toast._tm = setTimeout(() => t.classList.add("hidden"), 5000);
}

function clipIndex(id) {
  return (ST && ST.cands) ? ST.cands.findIndex(x => x.id === id) : -1;
}
function paintNav() {
  const idx = clipIndex(editing);
  $("#e_prev").disabled = idx <= 0;
  $("#e_next").disabled = idx < 0 || !ST || idx >= ST.cands.length - 1;
}
async function flushPending() {
  if (pending) {
    clearTimeout(pending);
    pending = null;
  }
  if (pendingPayload) {
    const body = pendingPayload;
    pendingPayload = null;
    try { await api("/api/update", body); } catch (e) {}
  }
}
async function stepClip(delta) {
  if (!ST || !editing) return;
  const idx = clipIndex(editing);
  const next = ST.cands[idx + delta];
  if (!next) return;
  await flushPending();
  await openEditor(next.id);
}
$("#e_prev").onclick = () => stepClip(-1);
$("#e_next").onclick = () => stepClip(1);

async function voteInEditor(dir) {
  const id = editing;
  if (!id) return;
  await rate(id, dir);
  if ($("#e_autonext").checked) {
    const idx = clipIndex(id);
    if (idx >= 0 && ST && idx < ST.cands.length - 1) {
      await stepClip(1);
    }
  }
}
$("#e_up").onclick = () => voteInEditor("up");
$("#e_down").onclick = () => voteInEditor("down");

function buildPresets() {
  const box = $("#e_presets"); box.innerHTML = "";
  if (!ST) return;
  Object.entries(ST.presets).forEach(([k, v]) => {
    const b = document.createElement("button"); b.dataset.v = k; b.textContent = v;
    b.onclick = () => patch({style: {preset: k}});
    box.appendChild(b);
  });
}
async function openEditor(id) {
  E = await api("/api/cand/" + id); editing = id;
  $("#editor").classList.remove("hidden");
  const v = $("#e_vid"); E._shown = E.rev;
  if (E.preview) v.src = "/media/" + E.preview + "?v=" + E.rev; else v.removeAttribute("src");
  paintEditor();
}
async function closeEditor() {
  await flushPending();
  editing = null; E = null;
  $("#editor").classList.add("hidden");
  const v = $("#e_vid"); try { v.pause(); } catch (e) {} v.removeAttribute("src");
}
$("#e_back").onclick = closeEditor;
function paintRate() {
  if (!ST) return;
  const c = ST.cands.find(x => x.id === editing); if (!c) return;
  $("#e_up").classList.toggle("on-up", c.rating === "up");
  $("#e_down").classList.toggle("on-down", c.rating === "down");
}
function paintEditor(light) {
  if (!E) return;
  const idx = clipIndex(E.id);
  const posTxt = (ST && idx >= 0) ? ` (${idx + 1}/${ST.cands.length})` : "";
  $("#e_title").textContent = "Clip " + E.id.slice(1) + posTxt + " · desde " + fmt(E.start);
  paintNav();
  segSet("#e_layout", E.layout, v => patch({layout: v}));
  segSet("#e_burn", E.burn ? "1" : "0", v => patch({burn: v === "1"}));
  segSet("#e_size", E.style.size || "M", v => patch({style: {size: v}}));
  $("#e_presets").querySelectorAll("button").forEach(b => b.classList.toggle("on", b.dataset.v === (E.style.preset || "clasico")));
  if (E.style.bottom != null) $("#e_bottom").value = E.style.bottom;
  paintFmt(); paintTpl();
  if (!light) { paintWords(); drawTL(); }
  paintRate();
  $("#e_l0").textContent = fmt(E.pad_start); $("#e_l1").textContent = fmt(E.pad_end);
  $("#e_lmid").textContent = "Clip: " + fmt(E.start) + " → " + fmt(E.end) + " (" + Math.round(E.end - E.start) + " s)";
}
function reactSet() { const s = new Set(); (E.react || []).forEach(p => p.split(" ").forEach(t => s.add(norm(t)))); return s; }
function paintWords() {
  const box = $("#e_words"); const rs = reactSet();
  box.innerHTML = '<div class="hint">Clic: ir · Doble clic: editar palabra · Shift+clic: borrar. Atenuado = fuera del rango actual.</div>';
  if (!E.words.length) { box.innerHTML += '<div class="hint">Sin transcripción (subtítulos desactivados).</div>'; return; }
  E.words.forEach((w, i) => {
    const s = document.createElement("span"); s.className = "w"; s.textContent = w[2]; s.dataset.i = i;
    if (w[0] < E.start - 0.01 || w[1] > E.end + 0.05) s.classList.add("out");
    if (w.length > 3 && Number(w[3]) < 0.55) {
      s.classList.add("uncertain");
    }
    if (rs.has(norm(w[2]))) s.classList.add("re");
    s.onclick = ev => {
      if (s.querySelector("input")) return;
      if (ev.shiftKey) { E.words.splice(i, 1); patch({words: E.words}); return; }
      const v = $("#e_vid"); if (w[0] >= E.start && w[0] <= E.end) v.currentTime = w[0] - E.start;
    };
    s.ondblclick = ev => {
      ev.stopPropagation();
      if (s.querySelector("input")) return;
      const inp = document.createElement("input");
      inp.className = "w-edit"; inp.value = w[2];
      s.textContent = ""; s.appendChild(inp); inp.focus(); inp.select();
      const commit = () => {
        const val = inp.value.trim();
        if (val) {
            w[2] = val;
            w[3] = 1.0;
            patch({words: E.words});
        }
        else paintWords();
      };
      inp.onkeydown = ke => {
        if (ke.key === "Enter") { ke.preventDefault(); commit(); }
        if (ke.key === "Escape") { ke.preventDefault(); paintWords(); }
      };
      inp.onblur = commit;
    };
    box.appendChild(s);
    box.appendChild(document.createTextNode(" "));
  });
}

async function patch(p, extra) {
  if (!E) return;
  if (p.fmt) Object.assign(E.fmt, p.fmt);
  if (p.tpl) E.tpl = Object.assign(E.tpl || {}, p.tpl);
  if (p.layout) E.layout = p.layout;
  if (p.burn !== undefined) E.burn = p.burn;
  if (p.style) Object.assign(E.style, p.style);
  if (p.start !== undefined) E.start = p.start;
  if (p.end !== undefined) E.end = p.end;
  paintEditor(!!(p.fmt || p.tpl || (p.style && "bottom" in p.style)));

  const body = {id: E.id, layout: E.layout, burn: E.burn, style: E.style, start: E.start, end: E.end, fmt: E.fmt, tpl: E.tpl};
  if (p.words) body.words = E.words;
  if (extra) Object.assign(body, extra);
  pendingPayload = body;

  clearTimeout(pending);
  pending = setTimeout(async () => {
    const toSend = pendingPayload; pendingPayload = null; pending = null;
    if (!toSend) return;
    $("#e_upd").textContent = "Actualizando vista previa…";
    try { await api("/api/update", toSend); } catch (e) { $("#e_upd").textContent = "Error: " + e.message; }
  }, 350);
}
function syncEditor(s) {
  const c = s.cands.find(x => x.id === editing); if (!c) return;
  $("#e_badge").classList.toggle("hidden", !c.rendering);
  if (c.rendering) { $("#e_upd").textContent = "Actualizando vista previa…"; return; }
  if (c.error) $("#e_upd").textContent = "Error al renderizar: " + c.error;
  else if ($("#e_upd").textContent.startsWith("Actualizando")) $("#e_upd").textContent = "";
  if (c.preview && (c.rev !== E._shown || !$("#e_vid").getAttribute("src"))) {
    E._shown = c.rev; E.rev = c.rev;
    const v = $("#e_vid"); v.src = "/media/" + c.preview + "?v=" + c.rev;
    api("/api/cand/" + c.id).then(full => { if (E && E.id === c.id) { E.start = full.start; E.end = full.end; E.words = full.words; paintEditor(); } });
  }
}
$("#e_bottom").oninput = ev => patch({style: {bottom: +ev.target.value}});
$("#e_bauto").onclick = () => { E.style.bottom = null; patch({style: {bottom: null}}); };
$("#e_play").onclick = () => { const v = $("#e_vid"); try { v.paused ? v.play() : v.pause(); } catch (e) {} };
document.addEventListener("keydown", ev => {
  if (!editing) return;
  const tag = ev.target && ev.target.tagName;
  if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
  if (ev.code === "Space") { ev.preventDefault(); $("#e_play").click(); }
  else if (ev.key === "Escape") { ev.preventDefault(); closeEditor(); }
  else if (ev.key === "ArrowLeft") { ev.preventDefault(); stepClip(-1); }
  else if (ev.key === "ArrowRight") { ev.preventDefault(); stepClip(1); }
});
$("#e_vid").ontimeupdate = () => {
  const v = $("#e_vid"); if (!E) return;
  $("#e_time").textContent = fmt(v.currentTime) + " / " + fmt(E.end - E.start);
  const t = E.start + v.currentTime;
  document.querySelectorAll("#e_words .w").forEach(w => { const x = E.words[+w.dataset.i]; w.classList.toggle("cur", !!x && t >= x[0] && t < x[1]); });
  drawTL();
};
$("#e_vid").onplay = () => $("#e_play").textContent = "⏸ Pausa";
$("#e_vid").onpause = () => $("#e_play").textContent = "▶ Reproducir";

function t2x(t, cv) {
  const span = Math.max(0.001, E.pad_end - E.pad_start);
  return (t - E.pad_start) / span * cv.width;
}
function drawTL() {
  const cv = $("#e_tl"); if (!E || !cv.getContext) return; const g = cv.getContext("2d"); if (!g) return;
  const W = cv.width, H = cv.height; g.clearRect(0, 0, W, H);
  const n = E.wave.length, bw = W / n;
  const x0 = t2x(E.start, cv), x1 = t2x(E.end, cv);
  g.fillStyle = "rgba(124,92,255,.22)"; g.fillRect(x0, 0, Math.max(0, x1 - x0), H);
  for (let i = 0; i < n; i++) {
    const h = Math.max(2, E.wave[i] * (H - 26)); const x = i * bw;
    g.fillStyle = (x >= x0 && x <= x1) ? "#a78bfa" : "#4a4f63";
    g.fillRect(x + 1, (H - h) / 2, Math.max(1, bw - 2), h);
  }
  g.fillStyle = "#fff"; [x0, x1].forEach(x => { g.fillRect(x - 2, 0, 4, H); g.beginPath(); g.arc(x, H / 2, 8, 0, 7); g.fill(); });
  const v = $("#e_vid"); if (v && v.currentTime) { const px = t2x(E.start + v.currentTime, cv); g.fillStyle = "#35d07f"; g.fillRect(px - 1, 0, 2, H); }
}
(function () {
  const cv = $("#e_tl"); let drag = null;
  const xt = ev => { const r = cv.getBoundingClientRect(); const f = (ev.clientX - r.left) / r.width; return E.pad_start + Math.min(1, Math.max(0, f)) * (E.pad_end - E.pad_start); };
  cv.onmousedown = ev => { if (!E) return; const t = xt(ev); const px = 14 / cv.getBoundingClientRect().width * (E.pad_end - E.pad_start);
    if (Math.abs(t - E.start) < px) drag = "start"; else if (Math.abs(t - E.end) < px) drag = "end"; else if (t > E.start && t < E.end) $("#e_vid").currentTime = t - E.start; };
  window.addEventListener("mousemove", ev => { if (!drag || !E) return; const t = xt(ev);
    if (drag === "start") E.start = Math.min(t, E.end - 2); else E.end = Math.max(t, E.start + 2); paintEditorLight(); });
  window.addEventListener("mouseup", () => { if (drag) { drag = null; patch({start: E.start, end: E.end}); } });
  function paintEditorLight() { drawTL(); $("#e_lmid").textContent = "Clip: " + fmt(E.start) + " → " + fmt(E.end) + " (" + Math.round(E.end - E.start) + " s)"; }
})();

/* ---------- plantilla (por clip y global) ---------- */
function paintTpl() {
  if (!E || !E.tpl) return;
  const set = (id, v) => { const el = $(id); if (el && document.activeElement !== el) el.checked = !!v; };
  set("#t_under", E.tpl.subs_pos === "avatar"); set("#t_color", E.tpl.color_words);
  set("#t_banner", E.tpl.banner); set("#t_card", E.tpl.end_card);
}
$("#t_under").onchange = ev => patch({tpl: {subs_pos: ev.target.checked ? "avatar" : "bottom"}});
$("#t_color").onchange = ev => patch({tpl: {color_words: ev.target.checked}});
$("#t_banner").onchange = ev => patch({tpl: {banner: ev.target.checked}});
$("#t_card").onchange = ev => patch({tpl: {end_card: ev.target.checked}});
(function () {
  const msg = t => { $("#g_msg").textContent = t || ""; };
  async function load() {
    const r = await api("/api/tpl"); const t = r.tpl;
    $("#g_subs").value = t.subs_pos; $("#g_color").checked = t.color_words;
    $("#g_banner").checked = t.banner; $("#g_bw").value = Math.round(t.banner_w * 100); $("#g_bb").value = t.banner_bottom;
    $("#g_card").checked = t.end_card;
    const img = $("#g_banner_img");
    if (r.banner) { img.src = "/api/tpl/banner?t=" + Date.now(); img.classList.remove("hidden"); } else img.classList.add("hidden");
    $("#g_banner_txt").textContent = r.banner ? "Banner cargado." : "Aún no has elegido un banner (PNG con fondo transparente).";
    $("#g_card_txt").textContent = r.final ? "Tarjeta cargada" + (r.final_seconds ? " (" + r.final_seconds.toFixed(1) + " s)." : ".") : "Aún no has elegido una tarjeta final.";
  }
  const read = () => ({subs_pos: $("#g_subs").value, color_words: $("#g_color").checked, banner: $("#g_banner").checked,
                       banner_w: +$("#g_bw").value / 100, banner_bottom: +$("#g_bb").value, end_card: $("#g_card").checked});
  $("#tpl_btn").onclick = async () => { $("#tplmod").classList.remove("hidden"); msg(""); try { await load(); } catch (e) { msg("Error: " + e.message); } };
  $("#g_close").onclick = () => $("#tplmod").classList.add("hidden");
  async function pick(kind, assetKind) {
    try {
      const r = await api("/api/browse", {kind}); if (!r.path) return;
      msg("Guardando…"); await api("/api/tpl/asset", {kind: assetKind, path: r.path}); await load(); msg("Listo.");
    } catch (e) { msg("Error: " + e.message); }
  }
  $("#g_banner_pick").onclick = () => pick("image", "banner");
  $("#g_card_pick").onclick = () => pick("card", "final");
  async function save(all) {
    try { await api("/api/tpl", {tpl: read(), apply_all: all}); msg(all ? "Guardado y aplicado a todos los clips." : "Guardado para los clips nuevos."); }
    catch (e) { msg("Error: " + e.message); }
  }
  $("#g_save").onclick = () => save(false);
  $("#g_all").onclick = () => save(true);
})();

const FM = ["cam_w", "cam_y", "game_s", "game_y", "game_zoom", "game_pan", "bg_dim"];
const FM_DEF = {cam_show: true, cam_w: 760, cam_y: 60, game_s: 1080, game_y: 580, game_zoom: 1, game_pan: 30, bg_dim: 0.25};
function paintFmt() {
  if (!E || !E.fmt) return;
  FM.forEach(k => { const el = $("#f_" + k); if (document.activeElement !== el) el.value = E.fmt[k]; });
  $("#f_cam_show").checked = !!E.fmt.cam_show;
  document.querySelectorAll("#fm_wrap .fmr").forEach(r => r.classList.toggle("hidden", !r.dataset.for.split(" ").includes(E.layout)));
}
FM.forEach(k => { $("#f_" + k).oninput = ev => patch({fmt: {[k]: +ev.target.value}}); });
$("#f_cam_show").onchange = ev => patch({fmt: {cam_show: ev.target.checked}});
$("#f_reset").onclick = () => patch({fmt: Object.assign({}, FM_DEF)});
$("#f_all").onclick = () => { patch({}, {apply_all: true}); toast("Formato aplicado a todos los clips"); };
$("#f_def").onclick = () => { patch({}, {save_default: true}); toast("Guardado como formato por defecto"); };

(function () {
  const img = $("#bm_img"), cv = $("#bm_cv"); let rect = null, drag = null;
  const draw = () => { const g = cv.getContext && cv.getContext("2d"); if (!g) return; g.clearRect(0, 0, cv.width, cv.height);
    if (!rect) return; g.fillStyle = "rgba(124,92,255,.25)"; g.fillRect(rect.x, rect.y, rect.w, rect.h);
    g.strokeStyle = "#a78bfa"; g.lineWidth = 3; g.strokeRect(rect.x, rect.y, rect.w, rect.h); };
  const pos = ev => { const r = cv.getBoundingClientRect(); return {x: Math.min(r.width, Math.max(0, ev.clientX - r.left)) * cv.width / r.width,
                                                                   y: Math.min(r.height, Math.max(0, ev.clientY - r.top)) * cv.height / r.height}; };
  const txt = () => { if (!rect) { $("#bm_txt").textContent = "Dibuja el rectángulo sobre la imagen."; return; }
    $("#bm_txt").textContent = "Zona: " + Math.round(rect.w / cv.width * 100) + "% × " + Math.round(rect.h / cv.height * 100) + "%"; };
  $("#f_box").onclick = () => { if (!E) return; $("#boxmod").classList.remove("hidden"); rect = null; txt();
    img.onload = () => { cv.width = img.clientWidth || 960; cv.height = img.clientHeight || 540;
      const b = E.fmt.box; if (b) rect = {x: b[0] / 1920 * cv.width, y: b[1] / 1080 * cv.height, w: b[2] / 1920 * cv.width, h: b[3] / 1080 * cv.height};
      draw(); txt(); };
    img.src = "/api/frame?id=" + E.id + "&t=" + Date.now(); };
  cv.onmousedown = ev => { drag = pos(ev); rect = {x: drag.x, y: drag.y, w: 1, h: 1}; draw(); };
  window.addEventListener("mousemove", ev => { if (!drag) return; const q = pos(ev);
    rect = {x: Math.min(drag.x, q.x), y: Math.min(drag.y, q.y), w: Math.abs(q.x - drag.x), h: Math.abs(q.y - drag.y)}; draw(); txt(); });
  window.addEventListener("mouseup", () => { drag = null; });
  $("#bm_cancel").onclick = () => $("#boxmod").classList.add("hidden");
  $("#bm_ok").onclick = async () => {
    if (!rect || rect.w < 8 || rect.h < 8) { $("#bm_txt").textContent = "Dibuja primero un rectángulo."; return; }
    const box = [rect.x / cv.width * 1920, rect.y / cv.height * 1080, rect.w / cv.width * 1920, rect.h / cv.height * 1080];
    try { await api("/api/box", {box}); E.fmt.box = box; $("#boxmod").classList.add("hidden"); toast("Zona de cámara guardada"); }
    catch (e) { $("#bm_txt").textContent = "Error: " + e.message; }
  };
})();

function paintVotes(s) {
  const L = s.labels; if (!L) return;
  $("#r_votes").textContent = L.model ? "🧠 Aprendí de " + L.model.n + " votos · 👍 " + L.good + " · 👎 " + L.bad
                                       : "👍 " + L.good + " · 👎 " + L.bad + " · con " + L.need + " votos aprendo tus gustos";
  $("#r_learn").classList.toggle("hidden", !L.can_learn);
}
$("#r_learn").onclick = async () => { try { const r = await api("/api/learn", {}); toast(r.msg); } catch (e) { toast("Error: " + e.message); } };

let dSince = 0, dOpen = false, dAll = [];
const tsfmt = t => { const m = Math.floor(t / 60), s = (t % 60).toFixed(1); return m + ":" + (s < 10 ? "0" : "") + s; };
function dAdd(l) {
  dAll.push(l); const log = $("#dlog");
  const row = document.createElement("div"); row.className = "ln " + l[2];
  const ts = document.createElement("span"); ts.className = "ts"; ts.textContent = tsfmt(l[1]);
  const m = document.createElement("span"); m.className = "m"; m.textContent = l[3];
  row.appendChild(ts); row.appendChild(m); log.appendChild(row);
}
function dSetOpen(v) {
  dOpen = v; $("#dtl").classList.toggle("hidden", !v); document.body.classList.toggle("dtl-open", v);
  $("#dtl_btn").classList.toggle("on", v);
  try { localStorage.setItem("clipper_dtl", v ? "1" : "0"); } catch (e) {}
  if (v) { dSince = 0; dAll = []; $("#dlog").innerHTML = ""; pollLog(); }
}
async function pollLog() {
  if (!dOpen) return;
  let r; try { r = await api("/api/log?since=" + dSince); } catch (e) { return; }
  if (r.count < dSince) { dSince = 0; dAll = []; $("#dlog").innerHTML = ""; return; }
  r.lines.forEach(dAdd); dSince = r.last;
  $("#d_time").textContent = "⏱ " + fmt(r.elapsed);
  const st = $("#d_state"); st.textContent = r.status === "error" ? "Error" : (r.busy ? "Trabajando…" : (r.status === "done" ? "Listo" : "Inactivo"));
  st.classList.toggle("run", !!r.busy);
  if (r.lines.length && $("#d_follow").checked) { const l = $("#dlog"); l.scrollTop = l.scrollHeight; }
}
$("#dtl_btn").onclick = () => dSetOpen(!dOpen);
$("#p_more").onclick = () => dSetOpen(true);
$("#d_close").onclick = () => dSetOpen(false);
$("#d_dbg").onchange = ev => $("#dlog").classList.toggle("nodebug", !ev.target.checked);
$("#d_clear").onclick = () => { $("#dlog").innerHTML = ""; dAll = []; };
$("#d_copy").onclick = async () => {
  const txt = dAll.map(l => "[" + tsfmt(l[1]) + "] " + (l[2] === "debug" ? "  " : "") + l[3]).join("\n");
  try { await navigator.clipboard.writeText(txt); toast("Registro copiado (" + dAll.length + " líneas)"); } catch (e) { prompt("Copia el registro:", txt.slice(0, 4000)); }
};
setInterval(pollLog, 900);
try { if (localStorage.getItem("clipper_dtl") === "1") dSetOpen(true); } catch (e) {}

initOpts();
poll(); setInterval(poll, 1000);
</script>
</body>
</html>
"""
