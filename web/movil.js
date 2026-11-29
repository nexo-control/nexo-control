"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  const { tr } = window.textos;
  window.textos.aplicar();
  const TEXTOS = { get reposo() { return tr("b.hablar"); }, get escuchando() { return tr("estado.escuchando"); },
    get pensando() { return tr("estado.pensando"); }, get hablando() { return tr("estado.hablando"); } };
  const U = { cpu: [70, 80], gpu: [75, 85], disco: [45, 50] };
  const MAX_SEGUNDOS = 30;
  let grabadora = null, trozos = [], corte = null, ocupado = false, cortado = false;
  let abriendo = false, inicioGrabacion = 0;
  const MIN_MS = 1000;  // un toque para terminar antes de 1 s es un toque de más: se ignora
  // Respuestas que llegan aunque el móvil haya salido de la aplicación: se recuerda hasta dónde se ha mirado
  // y qué peticiones ya se contestaron aquí, para no repetirlas al volver.
  function leerLS(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } }
  function guardarLS(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* nada */ } }
  let ultimoAviso = leerLS("nexo-ultimo-aviso", Date.now() / 1000);
  guardarLS("nexo-ultimo-aviso", ultimoAviso);  // desde ya: si la app se cierra, al volver se mira desde aquí
  const enCurso = new Set();
  const atendidas = new Set(leerLS("nexo-atendidas", []));
  function atendida(id) { if (!id) return; atendidas.add(id); guardarLS("nexo-atendidas", [...atendidas].slice(-40)); }
  function nuevaPeticion() {
    const id = (crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random().toString(36).slice(2)}`);
    enCurso.add(id);
    if (ultimoAviso > Date.now() / 1000 - 2) {  // la respuesta llegará después de esto: que no se la salte al volver
      ultimoAviso = Date.now() / 1000 - 2; guardarLS("nexo-ultimo-aviso", ultimoAviso);
    }
    return id;
  }
  let ultimo = { texto: "", audio: null };
  const reproductor = new Audio();

  const marcas = $("marcas");
  for (let i = 0; i < 60; i++) {
    const a = (i / 60) * Math.PI * 2, largo = i % 5 === 0 ? 14 : 6, r = 194;
    const l = document.createElementNS("http://www.w3.org/2000/svg", "line");
    l.setAttribute("x1", 200 + Math.cos(a) * r); l.setAttribute("y1", 200 + Math.sin(a) * r);
    l.setAttribute("x2", 200 + Math.cos(a) * (r - largo)); l.setAttribute("y2", 200 + Math.sin(a) * (r - largo));
    marcas.appendChild(l);
  }

  function nivel(v, [aviso, grave]) { return v == null ? "" : v >= grave ? "grave" : v >= aviso ? "aviso" : "ok"; }
  function anillo(id, pct, niv) {
    const p = Math.max(0, Math.min(100, pct || 0));
    $(id).style.strokeDasharray = `${p} ${100 - p}`;
    $(id).dataset.nivel = niv || "";
  }
  function fila(lista, textoIzq, textoDer, niv) {
    const li = document.createElement("li");
    const a = document.createElement("span"); a.textContent = textoIzq;
    const b = document.createElement("b"); b.textContent = textoDer;
    li.append(a, b); if (niv) li.dataset.nivel = niv; lista.appendChild(li);
  }

  // ----- pestañas: Nexo o VS Code (lo que se dice va a uno u otro) -----
  let vista = "nexo";
  // Otros ordenadores: en su pestaña, lo que se dice y los datos van a ese PC (este hace de puente)
  let equipo = null, equipoNombre = "";
  const fetchOriginal = window.fetch.bind(window);
  const RUTAS_EQUIPO = /^(estado|texto|voz)(\?|$)|^audio\//;
  const conEquipo = (u) => (equipo && typeof u === "string" && RUTAS_EQUIPO.test(u)) ? `equipo/${encodeURIComponent(equipo)}/${u}` : u;
  window.fetch = (u, o) => fetchOriginal(conEquipo(u), o);
  try { const g = localStorage.getItem("nexo-vista"); if (["vscode", "pantalla"].includes(g) || /^equipo:/.test(g || "")) vista = g; } catch (e) { /* nada */ }
  function ponerVista(v) {
    const boton = document.querySelector(`.muelle .icono[data-vista="${v}"]`);
    if (!boton) v = "nexo";  // un ordenador que ya no está
    vista = v;
    equipo = v.startsWith("equipo:") ? v.slice(7) : null;
    equipoNombre = equipo && boton ? boton.querySelector(".nombre").textContent : "";
    document.querySelector(".barra .marca").textContent = equipoNombre || "Nexo";
    document.body.dataset.vista = equipo ? "nexo" : v;
    document.body.dataset.equipo = equipo || "";
    document.querySelectorAll(".muelle .icono").forEach((b) => b.setAttribute("aria-pressed", b.dataset.vista === v ? "true" : "false"));
    try { localStorage.setItem("nexo-vista", v); } catch (e) { /* nada */ }
    $("b-nucleo").setAttribute("aria-label", tr(v === "vscode" ? "m.hablar_vscode" : "m.hablar_nexo"));
    $("entrada").placeholder = tr(v === "vscode" ? "m.ph_vscode" : "m.ph");
    setTimeout(() => {  // tras cargar todo el código
      if (v === "pantalla") { ajustar(); abrirPantalla(); } else cerrarPantalla();
    }, 0);
  }

  // ----- pantalla del ordenador en directo -----
  let wsP = null, urlImagen = null, zoom = 1, derecho = false;
  function abrirPantalla() {
    if (wsP || document.hidden) return;
    $("visor-estado").hidden = false; $("visor-estado").textContent = tr("m.pc_conectando");
    wsP = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/pantalla/ws`);
    wsP.binaryType = "blob";
    wsP.addEventListener("open", () => { if (compartiendo) { $("trackpad").hidden = false; mandarP({ tipo: "modo", trackpad: true }); } });
    wsP.onmessage = (ev) => {
      if (!(ev.data instanceof Blob)) return;
      const anterior = urlImagen;
      urlImagen = URL.createObjectURL(ev.data);
      $("pantalla").onload = () => {
        $("visor-estado").hidden = true;
        const img = $("pantalla");
        if (img.naturalWidth !== tamPc.w || img.naturalHeight !== tamPc.h) ajustar();
        if (anterior) URL.revokeObjectURL(anterior);
        if (wsP && wsP.readyState === 1) wsP.send(JSON.stringify({ tipo: "listo" }));
      };
      $("pantalla").src = urlImagen;
    };
    wsP.onclose = () => {
      const seguia = wsP !== null;
      wsP = null;
      if (seguia && vista === "pantalla" && !document.hidden) {
        $("visor-estado").hidden = false; $("visor-estado").textContent = tr("m.pc_cortado");
        setTimeout(abrirPantalla, 2000);
      }
    };
  }
  function cerrarPantalla() { if (wsP) { const w = wsP; wsP = null; w.close(); } }
  function mandarP(m) { if (wsP && wsP.readyState === 1) wsP.send(JSON.stringify(m)); }
  document.addEventListener("visibilitychange", () => {
    if (vista !== "pantalla") return;
    if (document.hidden) cerrarPantalla(); else abrirPantalla();  // no gastar datos con el móvil apagado
  });
  let giro = 0, tamPc = { w: 16, h: 9 };
  function ajustar() {
    const img = $("pantalla"), W = innerWidth, H = innerHeight;
    if (img.naturalWidth) tamPc = { w: img.naturalWidth, h: img.naturalHeight };
    const apaisado = tamPc.w > tamPc.h;
    giro = apaisado && H > W ? 90 : 0;  // móvil en vertical: se gira para usar todo el alto
    const ancho = giro ? tamPc.h : tamPc.w, alto = giro ? tamPc.w : tamPc.h;  // lo que ocupa ya girada
    const escala = Math.min(W / ancho, H / alto) * zoom;
    const lienzo = $("lienzo");
    lienzo.style.width = `${ancho * escala}px`; lienzo.style.height = `${alto * escala}px`;
    img.style.width = `${tamPc.w * escala}px`; img.style.height = `${tamPc.h * escala}px`;
    img.style.left = `${(ancho - tamPc.w) * escala / 2}px`; img.style.top = `${(alto - tamPc.h) * escala / 2}px`;
    img.style.transform = giro ? "rotate(90deg)" : "none";
  }
  addEventListener("resize", () => { if (vista === "pantalla") ajustar(); });
  function posicion(ev) {
    const r = $("lienzo").getBoundingClientRect();
    const u = (ev.clientX - r.left) / r.width, v = (ev.clientY - r.top) / r.height;
    return giro ? { x: v, y: 1 - u } : { x: u, y: v };  // girada 90°: el ancho del PC va de arriba abajo
  }
  function marcaToque(ev) {
    const v = $("visor"), r = v.getBoundingClientRect(), m = document.createElement("i");
    m.className = "marca-toque";
    m.style.left = `${ev.clientX - r.left + v.scrollLeft}px`; m.style.top = `${ev.clientY - r.top + v.scrollTop}px`;
    v.appendChild(m); setTimeout(() => m.remove(), 600);
  }
  // Pellizcar: dos dedos que se separan amplían, que se juntan alejan; el punto entre los dedos se queda quieto
  let pinza = null, finPinza = 0;
  const distancia = (t) => Math.hypot(t[0].clientX - t[1].clientX, t[0].clientY - t[1].clientY);
  $("visor").addEventListener("touchstart", (e) => {
    if (e.touches.length !== 2) return;
    pulsado = null;
    const v = $("visor"), r = v.getBoundingClientRect(), l = $("lienzo");
    const mx = (e.touches[0].clientX + e.touches[1].clientX) / 2 - r.left;
    const my = (e.touches[0].clientY + e.touches[1].clientY) / 2 - r.top;
    pinza = { d: distancia(e.touches), zoom, mx, my,
      cx: v.scrollLeft + mx - l.offsetLeft, cy: v.scrollTop + my - l.offsetTop };  // punto del lienzo bajo los dedos
  }, { passive: true });
  $("visor").addEventListener("touchmove", (e) => {
    if (!pinza || e.touches.length !== 2) return;
    e.preventDefault();
    const nuevo = Math.max(1, Math.min(5, pinza.zoom * distancia(e.touches) / pinza.d));
    if (Math.abs(nuevo - zoom) < 0.01) return;
    zoom = nuevo;
    ajustar();
    const v = $("visor"), l = $("lienzo"), k = zoom / pinza.zoom;
    v.scrollLeft = pinza.cx * k + l.offsetLeft - pinza.mx;
    v.scrollTop = pinza.cy * k + l.offsetTop - pinza.my;
  }, { passive: false });
  $("visor").addEventListener("touchend", (e) => {
    if (pinza && e.touches.length < 2) { pinza = null; finPinza = Date.now(); }
  });

  let pulsado = null;
  $("pantalla").addEventListener("pointerdown", (ev) => {
    if (pinza || !ev.isPrimary) { pulsado = null; return; }
    pulsado = { x: ev.clientX, y: ev.clientY, t: Date.now(), movido: false };
  });
  $("pantalla").addEventListener("pointermove", (ev) => {
    if (pulsado && Math.hypot(ev.clientX - pulsado.x, ev.clientY - pulsado.y) > 10) pulsado.movido = true;
  });
  $("pantalla").addEventListener("pointercancel", () => { pulsado = null; });
  $("pantalla").addEventListener("pointerup", (ev) => {
    if (!pulsado || pulsado.movido || pinza || Date.now() - finPinza < 400) { pulsado = null; return; }  // era arrastrar para moverse, no un toque
    const largo = Date.now() - pulsado.t > 550;
    pulsado = null;
    const p = posicion(ev);
    if (p.x < 0 || p.x > 1 || p.y < 0 || p.y > 1) return;
    marcaToque(ev);
    mandarP({ tipo: "clic", x: p.x, y: p.y, boton: largo || derecho ? "derecho" : "izquierdo" });
    if (derecho) { derecho = false; $("b-modo").setAttribute("aria-pressed", "false"); }
  });
  $("pantalla").addEventListener("dblclick", (ev) => { const p = posicion(ev); mandarP({ tipo: "clic", x: p.x, y: p.y, boton: "izquierdo" }); });
  $("pantalla").addEventListener("contextmenu", (ev) => ev.preventDefault());
  document.querySelectorAll("[data-zoom]").forEach((b) => {
    b.onclick = () => {
      zoom = Math.max(1, Math.min(4, zoom + Number(b.dataset.zoom) * 0.5));
      ajustar();
    };
  });
  document.querySelectorAll("[data-rueda]").forEach((b) => { b.onclick = () => mandarP({ tipo: "rueda", pasos: -Number(b.dataset.rueda) }); });
  document.querySelectorAll("[data-tecla]").forEach((b) => { b.onclick = () => mandarP({ tipo: "tecla", tecla: b.dataset.tecla }); });
  // Micrófono de Nexo siempre escuchando: cada frase se manda sola al callarse ~1 s, sin tocar nada.
  // Mientras Nexo contesta no se escucha (no se oye a sí mismo). Ruido o frases muy cortas: se ignoran.
  const SILENCIO_MS = 1100, MIN_VOZ_MS = 350, MAX_FRASE_MS = 25000;
  let micro = null, burbujaT = 0;
  function burbuja(html) {
    $("burbuja").innerHTML = html; $("burbuja").hidden = false;
    clearTimeout(burbujaT); burbujaT = setTimeout(() => { $("burbuja").hidden = true; }, 9000);
  }
  function hablaNexo() { return !reproductor.paused || ("speechSynthesis" in window && speechSynthesis.speaking); }
  function nuevaFrase() {
    if (!micro) return;
    const tipo = tipoAudio();
    const rec = new MediaRecorder(micro.flujo, tipo ? { mimeType: tipo } : undefined);
    const f = { rec, trozos: [], inicio: Date.now(), voz: 0, primeraVoz: 0, ultimaVoz: 0, enviar: false };
    rec.ondataavailable = (e) => e.data.size && f.trozos.push(e.data);
    rec.onstop = () => {
      if (f.enviar && f.voz >= MIN_VOZ_MS) mandarFrase(new Blob(f.trozos, { type: rec.mimeType || "audio/webm" }));
      if (micro && micro.frase === f) nuevaFrase();
    };
    micro.frase = f;
    rec.start();
  }
  async function mandarFrase(blob) {
    burbuja(tr("m.enviando"));
    const inicio = Date.now();
    try {
      const id = nuevaPeticion();
      const r = await fetch("voz", { method: "POST", body: blob, headers: { "Content-Type": blob.type, "X-Peticion": id }, credentials: "same-origin" });
      enCurso.delete(id);
      if (r.ok) atendida(id);
      if (!r.ok && Date.now() - inicio > 15000) return burbuja(tr("m.sigue"));
      if (!r.ok) { await guardarPendiente("voz", blob, blob.type); return burbuja(tr("m.apagado_guardo")); }
      const d = await r.json();
      if (!d.oido) { $("burbuja").hidden = true; return; }  // ruido: sin quejarse
      const esc = (t) => String(t).replace(/[&<>]/g, (x) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[x]));
      burbuja(`<b>${esc(tr("conv.tu"))}:</b> ${esc(d.oido)}<br><b>Nexo:</b> ${esc(d.respuesta)}`);
      decir({ texto: d.respuesta, audio: d.audio || null });
    } catch (e) {
      if (Date.now() - inicio > 15000) return burbuja(tr("m.sigue"));
      await guardarPendiente("voz", blob, blob.type);
      burbuja(tr("m.sin_conexion_guardo"));
    }
  }
  function vigilar() {
    if (!micro) return;
    const a = micro.analizador, datos = micro.datos;
    a.getFloatTimeDomainData(datos);
    let s = 0;
    for (let i = 0; i < datos.length; i++) s += datos[i] * datos[i];
    const nivel = Math.sqrt(s / datos.length), ahora = Date.now(), f = micro.frase;
    if (!f) return;
    if (hablaNexo()) {  // mientras contesta, lo grabado se tira
      if (f.voz || ahora - f.inicio > 1500) { f.enviar = false; f.rec.stop(); }
      return;
    }
    micro.ruido = micro.ruido * 0.97 + Math.min(nivel, micro.ruido * 2 + 0.002) * 0.03;  // fondo que se adapta
    const hayVoz = nivel > Math.max(0.015, micro.ruido * 3.2);
    $("b-micro").dataset.oyendo = hayVoz ? "si" : "no";
    $("b-herramientas").dataset.oyendo = hayVoz ? "si" : "no";
    if (hayVoz) {
      if (!f.primeraVoz) f.primeraVoz = ahora;
      f.voz += 100; f.ultimaVoz = ahora;
    }
    const largo = ahora - f.inicio;
    if (f.primeraVoz && ahora - f.ultimaVoz > SILENCIO_MS) { f.enviar = true; f.rec.stop(); }       // acabó la frase
    else if (f.primeraVoz && largo > MAX_FRASE_MS) { f.enviar = true; f.rec.stop(); }               // frase muy larga
    else if (!f.primeraVoz && largo > 6000) { f.enviar = false; f.rec.stop(); }                     // solo silencio
  }
  async function encenderMicro() {
    try {
      const flujo = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: true, autoGainControl: true } });
      const ctx = new (window.AudioContext || window.webkitAudioContext)();
      const analizador = ctx.createAnalyser(); analizador.fftSize = 2048;
      ctx.createMediaStreamSource(flujo).connect(analizador);
      micro = { flujo, ctx, analizador, datos: new Float32Array(analizador.fftSize), ruido: 0.005, frase: null,
        reloj: setInterval(vigilar, 100) };
      flujo.getAudioTracks().forEach((t) => t.addEventListener("ended", apagarMicro));
      $("b-micro").setAttribute("aria-pressed", "true");
      $("b-herramientas").dataset.micro = "si";
      document.querySelector('.app-menu[data-abre="nexo"]').dataset.micro = "si";  // con el menú cerrado se ve que está escuchando
      burbuja(tr("m.escucho_siempre"));
      nuevaFrase();
    } catch (e) {
      burbuja(tr("m.permiso_micro"));
    }
  }
  function apagarMicro() {
    if (!micro) return;
    const m = micro; micro = null;
    clearInterval(m.reloj);
    if (m.frase && m.frase.rec.state === "recording") { m.frase.enviar = false; m.frase.rec.stop(); }
    m.flujo.getTracks().forEach((t) => t.stop());
    m.ctx.close();
    $("b-micro").setAttribute("aria-pressed", "false"); $("b-micro").dataset.oyendo = "no";
    $("b-herramientas").dataset.micro = "no"; $("b-herramientas").dataset.oyendo = "no";
    document.querySelector('.app-menu[data-abre="nexo"]').dataset.micro = "no";
    burbuja(tr("m.micro_apagado"));
  }
  $("b-micro").onclick = () => { desbloquear(); if (micro) apagarMicro(); else encenderMicro(); };
  document.addEventListener("visibilitychange", () => { if (document.hidden) apagarMicro(); });

  // ----- compartir en la tele y trackpad -----
  let compartiendo = false;
  try { compartiendo = localStorage.getItem("nexo-tele") === "si"; } catch (e) { /* nada */ }
  async function buscarAparatos() {
    $("hoja-estado").textContent = tr("m.tele.buscando_largo");
    $("aparatos").replaceChildren();
    try {
      const r = await fetch("tele/aparatos", { credentials: "same-origin" });
      if (!r.ok) throw new Error();
      const d = await r.json();
      if (!d.aparatos.length) {
        $("hoja-estado").textContent = tr("m.tele.ninguna");
        return;
      }
      $("hoja-estado").textContent = tr("m.tele.elige");
      for (const a of d.aparatos) {
        const li = document.createElement("li"), b = document.createElement("button");
        b.type = "button"; b.dataset.listo = a.listo ? "si" : "no"; b.dataset.actual = a.ip === d.actual ? "si" : "no";
        const n = document.createElement("b"); n.textContent = a.nombre;
        const s = document.createElement("span"); s.textContent = a.listo ? a.ip : `${a.ip} · ${tr("m.tele.acepta")}`;
        b.append(n, s); b.onclick = () => compartirEn(a.ip, a.nombre);
        li.appendChild(b); $("aparatos").appendChild(li);
      }
    } catch (e) {
      $("hoja-estado").textContent = tr("m.tele.no_busca");
    }
  }
  async function compartirEn(ip, nombre) {
    $("hoja-estado").textContent = tr("m.tele.abriendo", { nombre });
    try {
      const r = await fetch("tele/compartir", { method: "POST", credentials: "same-origin",
        headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ip }) });
      const d = await r.json();
      if (!d.ok) { $("hoja-estado").textContent = d.error || tr("m.tele.no_comparte"); return; }
      $("hoja-tele").hidden = true;
      $("tp-titulo").textContent = tr("m.tele.en", { nombre });
      ponerTrackpad(true);
    } catch (e) {
      $("hoja-estado").textContent = tr("m.tele.reintenta");
    }
  }
  function ponerTrackpad(si) {
    compartiendo = si;
    try { localStorage.setItem("nexo-tele", si ? "si" : "no"); } catch (e) { /* nada */ }
    $("trackpad").hidden = !si;
    mandarP({ tipo: "modo", trackpad: si });
    if (!si) mandarP({ tipo: "listo" });
  }
  $("b-compartir").onclick = () => {
    $("herramientas").hidden = true; $("b-herramientas").setAttribute("aria-expanded", "false");
    $("hoja-tele").hidden = false; buscarAparatos();
  };
  // iPhone o Android: cada uno ve sus opciones (AirPlay en iPhone; Smart View y Chromecast en Android)
  const esIOS = /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  document.body.classList.add(esIOS ? "es-ios" : "es-android");
  $("paso-navegador").textContent = tr("m.tele.paso_navegador", { dir: `${location.host}/tv` });

  // AirPlay (iPhone), como YouTube: un vídeo en directo de la pantalla del PC que Safari manda a la tele
  let enAirplay = false, videoAirplay = null;
  $("b-airplay").onclick = async () => {
    const estado = (m) => { $("estado-airplay").textContent = m; };
    try {
      estado(tr("m.tele.preparando"));
      const { url } = await (await fetch("tele/cast", { method: "POST", credentials: "same-origin" })).json();
      if (!videoAirplay) {
        videoAirplay = document.createElement("video");
        videoAirplay.setAttribute("playsinline", ""); videoAirplay.setAttribute("x-webkit-airplay", "allow");
        videoAirplay.muted = true; videoAirplay.className = "video-airplay";
        document.body.appendChild(videoAirplay);
        videoAirplay.addEventListener("webkitcurrentplaybacktargetiswirelesschanged", () => {
          if (videoAirplay.webkitCurrentPlaybackTargetIsWireless) {
            enAirplay = true; $("hoja-tele").hidden = true; $("tp-titulo").textContent = tr("m.tele.en_airplay"); ponerTrackpad(true);
          } else if (enAirplay) {
            enAirplay = false; ponerTrackpad(false);
            fetch("tele/cast/parar", { method: "POST", credentials: "same-origin" }).catch(() => {});
          }
        });
      }
      videoAirplay.src = url;
      videoAirplay.play().catch(() => {});
      if (typeof videoAirplay.webkitShowPlaybackTargetPicker !== "function") { estado(tr("m.tele.airplay_sin")); return; }
      videoAirplay.webkitShowPlaybackTargetPicker();
      estado(tr("m.tele.airplay_elige"));
    } catch (err) {
      estado(tr("m.tele.error_imagen"));
    }
  };
  async function pararAirplay() {
    if (!videoAirplay) return;
    enAirplay = false;
    try { videoAirplay.pause(); videoAirplay.removeAttribute("src"); videoAirplay.load(); } catch (e) { /* nada */ }
    try { await fetch("tele/cast/parar", { method: "POST", credentials: "same-origin" }); } catch (e) { /* nada */ }
  }

  // Modo tele: el ordenador a pantalla completa y en horizontal, para duplicarlo con el móvil (Smart View, AirPlay…)
  $("b-espejo").onclick = async () => {
    $("hoja-tele").hidden = true;
    if (compartiendo) ponerTrackpad(false);
    $("b-nitido").setAttribute("aria-pressed", "true");
    mandarP({ tipo: "calidad", alta: true });
    document.body.classList.add("modo-tele");
    try { await document.documentElement.requestFullscreen({ navigationUI: "hide" }); } catch (e) { /* sin pantalla completa */ }
    try { await screen.orientation.lock("landscape"); } catch (e) { /* girar a mano */ }
    setTimeout(ajustar, 300);
  };
  document.addEventListener("fullscreenchange", () => {
    if (!document.fullscreenElement && document.body.classList.contains("modo-tele")) {
      document.body.classList.remove("modo-tele");
      try { screen.orientation.unlock(); } catch (e) { /* nada */ }
      setTimeout(ajustar, 300);
    }
  });

  // Cast como YouTube (Android): el móvil elige la tele con Chromecast y la tele reproduce el directo
  let enCast = false;
  $("b-cast").onclick = async () => {
    const estado = (m) => { $("estado-cast").textContent = m; };
    if (!window.castListo || !window.cast || !cast.framework) { estado(tr("m.tele.cast_sin")); return; }
    try {
      const ctx = cast.framework.CastContext.getInstance();
      ctx.setOptions({ receiverApplicationId: chrome.cast.media.DEFAULT_MEDIA_RECEIVER_APP_ID,
                       autoJoinPolicy: chrome.cast.AutoJoinPolicy.ORIGIN_SCOPED });
      estado(tr("m.tele.cast_elige"));
      await ctx.requestSession();
      estado(tr("m.tele.preparando"));
      const { url } = await (await fetch("tele/cast", { method: "POST", credentials: "same-origin" })).json();
      const info = new chrome.cast.media.MediaInfo(url, "application/x-mpegurl");
      info.streamType = chrome.cast.media.StreamType.LIVE;
      info.hlsSegmentFormat = chrome.cast.media.HlsSegmentFormat.TS;
      info.hlsVideoSegmentFormat = chrome.cast.media.HlsVideoSegmentFormat.MPEG2_TS;
      info.metadata = new chrome.cast.media.GenericMediaMetadata(); info.metadata.title = "Nexo";
      const pet = new chrome.cast.media.LoadRequest(info); pet.autoplay = true;
      await ctx.getCurrentSession().loadMedia(pet);
      enCast = true; $("hoja-tele").hidden = true; $("tp-titulo").textContent = tr("m.tele.en_cast"); ponerTrackpad(true);
    } catch (err) {
      const codigo = (err && (err.code || err)) + "";
      estado(codigo.includes("cancel") ? tr("m.tele.cast_cancelado") : tr("m.tele.cast_error", { error: codigo }));
    }
  };
  async function pararCast() {
    if (!enCast) return;
    enCast = false;
    try { cast.framework.CastContext.getInstance().endCurrentSession(true); } catch (e) { /* nada */ }
    try { await fetch("tele/cast/parar", { method: "POST", credentials: "same-origin" }); } catch (e) { /* nada */ }
  }

  // Tele por internet: el número que muestra la página de la tele (vale aunque el PC no vea la tele en la red)
  $("f-codigo-tele").addEventListener("submit", async (e) => {
    e.preventDefault();
    const codigo = $("codigo-tele").value.replace(/\D/g, "");
    if (codigo.length !== 6) { $("estado-codigo").textContent = tr("m.tele.numero_6"); return; }
    try {
      const d = await (await fetch("tele/codigo", { method: "POST", credentials: "same-origin",
        headers: { "Content-Type": "application/json" }, body: JSON.stringify({ codigo }) })).json();
      if (!d.ok) { $("estado-codigo").textContent = tr("m.tele.numero_mal"); return; }
      $("codigo-tele").value = ""; $("hoja-tele").hidden = true;
      $("tp-titulo").textContent = tr("m.tele.en_tele"); ponerTrackpad(true);
    } catch (err) {
      $("estado-codigo").textContent = tr("m.tele.numero_error");
    }
  });
  $("b-buscar").onclick = buscarAparatos;
  $("b-cerrar-hoja").onclick = () => { $("hoja-tele").hidden = true; };
  $("b-parar-tele").onclick = async () => {
    ponerTrackpad(false);
    await pararCast();
    await pararAirplay();
    try { await fetch("tele/parar", { method: "POST", credentials: "same-origin" }); } catch (e) { /* nada */ }
  };
  document.querySelectorAll("[data-tp-tecla]").forEach((b) => { b.onclick = () => mandarP({ tipo: "tecla", tecla: b.dataset.tpTecla }); });
  $("f-tp-teclado").addEventListener("submit", (e) => {
    e.preventDefault();
    const t = $("tp-teclado").value;
    if (t) { mandarP({ tipo: "escribir", texto: t }); $("tp-teclado").value = ""; }
  });
  $("b-tp-micro").onclick = () => {
    $("b-micro").click();  // el mismo micrófono siempre escuchando de la pantalla
    setTimeout(() => $("b-tp-micro").setAttribute("aria-pressed", micro ? "true" : "false"), 1200);
  };

  // Gestos del trackpad
  const zona = $("tp-zona"), dedos = new Map();
  let gesto = null, pendienteX = 0, pendienteY = 0, enviarMov = false, ultimoToque = 0, toqueSimple = null;
  function acelerar(d, dt) {  // más rápido el dedo, más lejos va el ratón (como un trackpad de portátil)
    const v = Math.abs(d) / Math.max(dt, 8);
    return d * (1.6 + Math.min(v * 2.2, 3.4));
  }
  function vaciarMovimiento() {
    enviarMov = false;
    if (pendienteX || pendienteY) { mandarP({ tipo: "mover", dx: pendienteX, dy: pendienteY }); pendienteX = pendienteY = 0; }
  }
  zona.addEventListener("pointerdown", (e) => {
    zona.setPointerCapture(e.pointerId);
    dedos.set(e.pointerId, { x: e.clientX, y: e.clientY, t: performance.now() });
    if (dedos.size === 1) {
      gesto = { tipo: "uno", inicio: performance.now(), x0: e.clientX, y0: e.clientY, movido: false, arrastre: false };
      gesto.reloj = setTimeout(() => {  // mantener sin mover: empieza a arrastrar
        if (gesto && gesto.tipo === "uno" && !gesto.movido) {
          gesto.arrastre = true; zona.dataset.arrastrando = "si";
          mandarP({ tipo: "arrastre", apretado: true });
          if (navigator.vibrate) navigator.vibrate(30);
        }
      }, 450);
    } else if (dedos.size === 2) {
      if (gesto) clearTimeout(gesto.reloj);
      gesto = { tipo: "dos", inicio: performance.now(), movido: false, acumulado: 0 };
    }
  });
  zona.addEventListener("pointermove", (e) => {
    const d = dedos.get(e.pointerId);
    if (!d || !gesto) return;
    const ahora = performance.now(), dx = e.clientX - d.x, dy = e.clientY - d.y, dt = ahora - d.t;
    dedos.set(e.pointerId, { x: e.clientX, y: e.clientY, t: ahora });
    if (gesto.tipo === "uno") {
      if (Math.hypot(e.clientX - gesto.x0, e.clientY - gesto.y0) > 8) { gesto.movido = true; clearTimeout(gesto.reloj); }
      pendienteX += acelerar(dx, dt); pendienteY += acelerar(dy, dt);
      if (!enviarMov) { enviarMov = true; requestAnimationFrame(vaciarMovimiento); }
    } else if (gesto.tipo === "dos") {
      gesto.acumulado += dy / 2;  // cada dedo cuenta la mitad
      if (Math.abs(gesto.acumulado) > 6) gesto.movido = true;
      while (Math.abs(gesto.acumulado) >= 28) {
        const paso = gesto.acumulado > 0 ? 1 : -1;
        mandarP({ tipo: "rueda", pasos: paso });  // dedos hacia abajo = la página sube, como en el móvil
        gesto.acumulado -= paso * 28;
      }
    }
  });
  function soltar(e) {
    dedos.delete(e.pointerId);
    if (!gesto || dedos.size > 0) return;
    const g = gesto; gesto = null; clearTimeout(g.reloj);
    const corto = performance.now() - g.inicio < 300;
    if (g.tipo === "uno") {
      if (g.arrastre) { mandarP({ tipo: "arrastre", apretado: false }); zona.dataset.arrastrando = "no"; return; }
      if (g.movido || !corto) return;
      const ahora = performance.now();
      if (toqueSimple && ahora - ultimoToque < 320) {  // segundo toque: doble clic
        clearTimeout(toqueSimple); toqueSimple = null;
        mandarP({ tipo: "clic_aqui", boton: "doble" });
      } else {
        ultimoToque = ahora;
        toqueSimple = setTimeout(() => { toqueSimple = null; mandarP({ tipo: "clic_aqui", boton: "izquierdo" }); }, 320);
      }
    } else if (g.tipo === "dos" && !g.movido && corto) {
      mandarP({ tipo: "clic_aqui", boton: "derecho" });
    }
  }
  zona.addEventListener("pointerup", soltar);
  zona.addEventListener("pointercancel", soltar);
  zona.addEventListener("contextmenu", (e) => e.preventDefault());

  // Menú en dos pasos: iconos → opciones de uno
  const NOMBRES_MENU = { nexo: "Nexo", get raton() { return tr("m.raton"); }, get vista() { return tr("m.vista"); },
    get teclado() { return tr("m.teclado"); }, get tele() { return tr("m.tele"); } };
  function menuInicio() {
    $("inicio-menu").hidden = false; $("cabecera-menu").hidden = true;
    document.querySelectorAll(".apartado").forEach((s) => { s.hidden = true; });
  }
  function abrirApartado(clave) {
    $("inicio-menu").hidden = true; $("cabecera-menu").hidden = false;
    $("titulo-menu").textContent = NOMBRES_MENU[clave];
    document.querySelectorAll(".apartado").forEach((s) => { s.hidden = s.id !== `ap-${clave}`; });
  }
  document.querySelectorAll(".app-menu").forEach((b) => { b.onclick = () => abrirApartado(b.dataset.abre); });
  $("b-volver").onclick = menuInicio;
  menuInicio();

  $("b-herramientas").onclick = () => {
    const ver = $("herramientas").hidden;
    if (ver) menuInicio();
    $("herramientas").hidden = !ver;
    $("b-herramientas").setAttribute("aria-expanded", ver ? "true" : "false");
  };
  $("b-salir").onclick = () => { apagarMicro(); ponerVista("nexo"); };
  $("b-modo").onclick = () => { derecho = !derecho; $("b-modo").setAttribute("aria-pressed", derecho ? "true" : "false"); };
  $("b-nitido").onclick = () => {
    const alta = $("b-nitido").getAttribute("aria-pressed") !== "true";
    $("b-nitido").setAttribute("aria-pressed", alta ? "true" : "false");
    mandarP({ tipo: "calidad", alta });
  };
  $("f-teclado").addEventListener("submit", (e) => {
    e.preventDefault();
    const t = $("teclado").value;
    if (t) { mandarP({ tipo: "escribir", texto: t }); $("teclado").value = ""; }
  });
  document.querySelectorAll(".muelle .icono").forEach((b) => { b.onclick = () => ponerVista(b.dataset.vista); });
  const vistaGuardada = vista;  // la de un ordenador se pone cuando llega su pestaña
  ponerVista(vista.startsWith("equipo:") ? "nexo" : vista);
  // Añadir o quitar ordenadores desde el móvil (se comprueba que contestan antes de guardarlos)
  function abrirEquipos(lista) {
    $("eq-estado").textContent = "";
    const ul = $("eq-lista"); ul.innerHTML = "";
    for (const e of lista) {
      const li = document.createElement("li"), q = document.createElement("button");
      li.textContent = e.nombre; q.className = "boton"; q.type = "button"; q.textContent = tr("eq.quitar");
      q.onclick = async () => {
        await fetchOriginal("equipos/quitar", { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ id: e.id }) });
        if (vista === `equipo:${e.id}`) ponerVista("nexo");
        location.reload();
      };
      li.appendChild(q); ul.appendChild(li);
    }
    $("hoja-equipo").hidden = false;
  }
  $("eq-cerrar").onclick = () => { $("hoja-equipo").hidden = true; };
  $("eq-anadir").onclick = async () => {
    const nombre = $("eq-nombre").value.trim(), direccion = $("eq-direccion").value.trim(), codigo = $("eq-codigo").value.trim();
    if (!nombre || !direccion || !codigo) { $("eq-estado").textContent = tr("eq.faltan"); return; }
    $("eq-estado").textContent = tr("eq.comprobando");
    $("eq-anadir").disabled = true;
    try {
      const r = await fetchOriginal("equipos/anadir", { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ nombre, direccion, codigo }) });
      const d = await r.json();
      if (!r.ok) { $("eq-estado").textContent = d.error || tr("eq.error"); return; }
      try { localStorage.setItem("nexo-vista", `equipo:${d.id}`); } catch (er) { /* nada */ }
      location.reload();
    } catch (er) {
      $("eq-estado").textContent = tr("eq.error");
    } finally { $("eq-anadir").disabled = false; }
  };
  // Una pestaña por cada otro ordenador con Nexo (se añaden con «nexo_cli.py equipo añadir»)
  (async () => {
    try {
      const lista = await (await fetchOriginal("equipos", { credentials: "same-origin" })).json();
      const muelle = document.querySelector(".muelle");
      for (const e of lista) {
        const b = document.createElement("button");
        b.className = "icono equipo"; b.type = "button"; b.dataset.vista = `equipo:${e.id}`; b.setAttribute("aria-pressed", "false");
        b.innerHTML = '<span class="baldosa"><svg viewBox="0 0 48 48" aria-hidden="true"><rect x="9" y="8" width="30" height="21" rx="2.5" fill="none" stroke="currentColor" stroke-width="3"/><path d="M6 36h36" stroke="currentColor" stroke-width="3" stroke-linecap="round"/><circle cx="24" cy="18.5" r="4" fill="currentColor"/></svg></span><span class="nombre"></span>';
        b.querySelector(".nombre").textContent = e.nombre;
        b.onclick = () => ponerVista(b.dataset.vista);
        muelle.appendChild(b);
      }
      const mas = document.createElement("button");
      mas.className = "icono anadir-equipo"; mas.type = "button"; mas.setAttribute("aria-label", tr("eq.titulo"));
      mas.innerHTML = '<span class="baldosa"><svg viewBox="0 0 48 48" aria-hidden="true"><path d="M24 12v24M12 24h24" stroke="currentColor" stroke-width="3.4" stroke-linecap="round"/></svg></span><span class="nombre"></span>';
      mas.querySelector(".nombre").textContent = tr("eq.boton");
      mas.onclick = () => abrirEquipos(lista);
      muelle.appendChild(mas);
      const g = vistaGuardada;
      if (g && g.startsWith("equipo:") && document.querySelector(`.muelle .icono[data-vista="${g}"]`)) ponerVista(g);
    } catch (er) { /* sin otros ordenadores */ }
  })();
  function destino(ruta) { return vista === "vscode" ? `${ruta}?destino=vscode` : ruta; }

  function medidor(id, d) {
    const g = $(id), p = d ? Math.max(0, Math.min(100, d.pct)) : 0;
    g.querySelector(".dato").style.strokeDasharray = `${p} ${100 - p}`;
    g.dataset.nivel = !d ? "" : d.pct >= 90 ? "grave" : d.pct >= 70 ? "aviso" : "";
    g.querySelector(".pct").textContent = d ? `${d.pct} %` : "--";
    g.querySelector(".renueva").textContent = !d ? tr("uso.sin") : d.renovada ? tr("uso.renovada") : tr("uso.renueva", { cuando: d.renueva });
  }
  // Cuadradito: el código que escribe Claude aparece letra a letra; si no escribe, lo que está haciendo
  let ultimaActividad = null, escribiendo = false;
  const colaCodigo = [];
  function siguienteCodigo() {
    const e = colaCodigo.shift();
    if (!e) { escribiendo = false; return; }
    escribiendo = true;
    $("cod-fichero").textContent = e.fichero || "";
    const el = $("cod-texto"), texto = e.texto || "", porPaso = Math.max(1, Math.ceil(texto.length / 300));
    let i = 0;
    (function paso() {
      i = Math.min(texto.length, i + porPaso);
      el.textContent = texto.slice(0, i).split("\n").slice(-30).join("\n");
      if (i < texto.length) requestAnimationFrame(paso); else setTimeout(siguienteCodigo, 1000);
    })();
  }
  function pintarActividad(lista, trabajando) {
    const ultima = lista[lista.length - 1];
    const firma = JSON.stringify(ultima || null);
    if (ultimaActividad === null) {  // al abrir: lo último, sin animación
      const cod = [...lista].reverse().find((e) => e.tipo === "codigo");
      if (cod) { $("cod-fichero").textContent = cod.fichero || ""; $("cod-texto").textContent = cod.texto.split("\n").slice(-30).join("\n"); }
      else $("cod-texto").innerHTML = `<span class="espera">${esc(tr("cod.espera"))}</span>`;
    } else if (firma !== ultimaActividad && ultima) {
      if (ultima.tipo === "codigo") { colaCodigo.push(ultima); if (colaCodigo.length > 4) colaCodigo.shift(); if (!escribiendo) siguienteCodigo(); }
    }
    ultimaActividad = firma;
    const pasos = $("cod-pasos"); pasos.replaceChildren();
    for (const e of lista.slice(-5)) {
      const li = document.createElement("li");
      li.textContent = e.tipo === "codigo" ? tr("cod.escribiendo", { fichero: e.fichero || tr("cod.codigo") }) : e.texto;
      pasos.appendChild(li);
    }
  }
  // Barra y frase: «Pensando…» / «Trabajando…» con el tiempo que lleva, o «En reposo»
  let inicioTrabajo = 0, faseVs = "reposo";
  function pintarFase(fase) {
    if (fase !== "reposo" && !inicioTrabajo) inicioTrabajo = Date.now();
    if (fase === "reposo") inicioTrabajo = 0;
    faseVs = fase;
    $("progreso").dataset.fase = fase; $("cod-fase").dataset.fase = fase;
    textoFase();
  }
  function textoFase() {
    if (faseVs === "reposo") { $("cod-fase").textContent = tr("estado.reposo"); return; }
    const s = Math.round((Date.now() - inicioTrabajo) / 1000);
    const t = s < 60 ? `${s} s` : `${Math.floor(s / 60)} min ${s % 60} s`;
    $("cod-fase").textContent = `${tr(faseVs === "pensando" ? "estado.pensando" : "estado.trabajando")}… ${t}`;
  }
  setInterval(textoFase, 1000);

  // ----- modelo y potencia de Claude en VS Code (/model y /effort escritos en el chat) -----
  const ajustePendiente = { modelo: null, potencia: null, hasta: 0 };
  function llenarSelect(sel, lista) {
    if (sel.options.length === lista.length + 1) return;
    sel.replaceChildren();
    const nada = document.createElement("option"); nada.value = ""; nada.textContent = "--"; nada.disabled = true;
    sel.appendChild(nada);
    for (const o of lista) {
      const op = document.createElement("option"); op.value = o.valor; op.textContent = o.nombre; sel.appendChild(op);
    }
  }
  function pintarAjustes(a) {
    if (!a) return;
    const pares = [["modelo", $("sel-modelo"), a.modelos], ["potencia", $("sel-potencia"), a.potencias]];
    for (const [tipo, sel, lista] of pares) {
      llenarSelect(sel, lista || []);
      if (document.activeElement === sel) continue;            // no cambiarlo mientras se elige
      const valor = Date.now() < ajustePendiente.hasta && ajustePendiente[tipo] ? ajustePendiente[tipo] : a[tipo];
      sel.value = valor || "";
    }
  }
  async function cambiarAjuste(tipo, sel) {
    const nombre = sel.options[sel.selectedIndex] ? sel.options[sel.selectedIndex].textContent : sel.value;
    $("ajuste-estado").textContent = tr(tipo === "modelo" ? "ajustes.cambiando_modelo" : "ajustes.cambiando_potencia", { nombre });
    ajustePendiente[tipo] = sel.value; ajustePendiente.hasta = Date.now() + 30000;
    try {
      const r = await fetch("vscode/ajuste", { method: "POST", credentials: "same-origin",
        headers: { "Content-Type": "application/json" }, body: JSON.stringify({ tipo, valor: sel.value }) });
      const d = await r.json();
      $("ajuste-estado").textContent = r.ok ? tr("ajustes.hecho", { nombre }) : tr(d.error === "vscode" ? "ajustes.sin_vscode" : "ajustes.fallo");
    } catch (e) {
      $("ajuste-estado").textContent = tr("ajustes.fallo");
    }
  }
  $("sel-modelo").addEventListener("change", (e) => cambiarAjuste("modelo", e.target));
  $("sel-potencia").addEventListener("change", (e) => cambiarAjuste("potencia", e.target));

  function pintarVscode(v) {
    if (!v) return;
    pintarActividad(v.actividad || [], v.trabajando);
    pintarFase(v.fase || (v.trabajando ? "trabajando" : "reposo"));
    const u = v.uso || {};
    medidor("g-sesion", u.sesion); medidor("g-semana", u.semana);
    $("m-sesion").querySelector(".valor").textContent = u.sesion ? u.sesion.pct : "--";
    $("m-semana").querySelector(".valor").textContent = u.semana ? u.semana.pct : "--";
    pintarAjustes(v.ajustes);
    const c = v.cuenta || {}, ul = $("cuenta"); ul.replaceChildren();
    for (const [k, x] of [[tr("cuenta.acceso"), c.metodo], [tr("cuenta.correo"), c.correo], [tr("cuenta.org"), c.organizacion], [tr("cuenta.plan"), c.plan]]) fila(ul, k, x || "--");
    $("vs-titulo").textContent = (v.trabajando ? `${tr("estado.trabajando")} · ` : "") + (v.titulo || "");
    const ol = $("vs-mensajes"); ol.replaceChildren();
    for (const m of (v.eventos || []).slice().reverse()) {
      const li = document.createElement("li"); li.dataset.quien = m.tipo === "tu" ? "tu" : "claude"; li.textContent = m.texto;
      ol.appendChild(li);
    }
  }

  // ----- lo mismo que la pantalla del PC -----
  function pintar(e) {
    if (e.idioma && window.textos.ponerIdioma(e.idioma)) ponerVista(vista);
    const d = e.datos;
    if (d) {
      const t = d.temperaturas || {}, rec = !!t.reciente;
      for (const [id, v, u] of [["m-cpu", t.cpu, U.cpu], ["m-gpu", t.gpu, U.gpu]]) {
        $(id).querySelector(".valor").textContent = rec && v != null ? v : "--";
        $(id).dataset.nivel = rec ? nivel(v, u) : "";
      }
      $("nota-temps").hidden = rec;
      const dt = $("discos-temp"); dt.replaceChildren();
      for (const [n, v] of Object.entries(rec ? t.discos || {} : {})) fila(dt, n, `${v} °C`, nivel(v, U.disco));
      anillo("a-temp", rec ? t.cpu : 0, rec ? nivel(t.cpu, U.cpu) : "");
      anillo("a-ram", d.ram_uso, nivel(d.ram_uso, [80, 90]));
      anillo("a-cpu", d.cpu_uso, "");
      $("u-cpu").value = d.cpu_uso; $("u-cpu-t").textContent = `${Math.round(d.cpu_uso)} %`;
      $("u-ram").value = d.ram_uso; $("u-ram-t").textContent = `${Math.round(d.ram_uso)} %`;
      const dl = $("discos-libre"); dl.replaceChildren();
      for (const k of d.discos || []) {
        const li = document.createElement("li");
        const b = document.createElement("b"); b.textContent = k.letra;
        const m = document.createElement("meter"); m.min = 0; m.max = 100; m.low = 15; m.optimum = 100; m.value = k.pct_libre;
        const s = document.createElement("span"); s.textContent = `${Math.round(k.libre_gb)} GB`;
        li.append(b, m, s); dl.appendChild(li);
      }
    }
    const av = $("avisos"); av.replaceChildren();
    for (const a of e.avisos || []) {
      const li = document.createElement("li"); li.className = "aviso"; li.dataset.nivel = a.nivel; li.textContent = a.texto;
      av.appendChild(li);
    }
    pintarVscode(e.vscode);
    $("tiempo").hidden = !e.tiempo; $("tiempo").textContent = e.tiempo || "";
    const ol = $("mensajes"); ol.replaceChildren();
    if (!(e.historial || []).length) {
      const li = document.createElement("li"); li.className = "vacio"; li.textContent = tr("m.sin_conversacion"); ol.appendChild(li);
    }
    for (const m of (e.historial || []).slice().reverse()) {
      const li = document.createElement("li"); li.dataset.quien = m.quien; li.textContent = m.texto;
      const h = document.createElement("span"); h.className = "hora";
      h.textContent = `${m.quien === "tu" ? tr("conv.tu") : "Nexo"}${m.origen === "movil" ? tr("conv.movil") : ""}, ${m.hora || ""}`;
      li.appendChild(h); ol.appendChild(li);
    }
  }

  async function refrescar() {
    try {
      const r = await fetch(document.visibilityState === "visible" ? "estado?visible=1" : "estado", { credentials: "same-origin" });
      const bEq = equipo && document.querySelector(`.muelle .icono[data-vista="equipo:${equipo}"]`);
      if (bEq) bEq.classList.toggle("apagado", !r.ok);
      if (equipo && !r.ok) { $("linea").textContent = tr("equipo.apagado", { nombre: equipoNombre }); return; }
      if (r.ok) {
        const e = await r.json();
        pintar(e);
        if (e.en_curso > 0 && !ocupado && !enCurso.size && $("nucleo").dataset.estado === "reposo") {
          estado("pensando", tr("m.sigue_largo"));
        } else if (!e.en_curso && !ocupado && $("nucleo").dataset.estado === "pensando" && !enCurso.size) {
          estado("reposo", tr("m.linea"));
        }
      }
    } catch (e) { /* sin conexión: se reintenta */ }
  }

  async function mirarAvisos() {
    try {
      const r = await fetch(`avisos?desde=${ultimoAviso}`, { credentials: "same-origin" });
      if (!r.ok) return;
      const d = await r.json();
      ultimoAviso = d.ahora;
      guardarLS("nexo-ultimo-aviso", ultimoAviso);
      for (const x of d.respuestas || []) {
        if (!x.id || atendidas.has(x.id) || enCurso.has(x.id)) continue;  // ya contestada aquí, o la espera sigue viva
        atendida(x.id);
        if (navigator.vibrate) navigator.vibrate(120);
        $("dicho").textContent = x.texto;
        decir({ texto: x.texto, audio: x.audio || null });
      }
      for (const a of d.avisos) {
        if (navigator.vibrate) navigator.vibrate([300, 150, 300]);
        decir({ texto: a.texto, audio: null });
      }
      if (document.visibilityState === "visible") {  // con Nexo abierto en el móvil, VS Code habla por aquí
        for (const a of d.vscode || []) {
          if (navigator.vibrate) navigator.vibrate(120);
          decir({ texto: a.texto.replace(/[*`#|>_]+/g, " ").replace(/\s+/g, " ").trim(), audio: null });
        }
      }
    } catch (e) { /* se reintenta */ }
  }

  // ----- hablar y escuchar -----
  function estado(v, linea) {
    $("nucleo").dataset.estado = v;
    $("estado-texto").textContent = TEXTOS[v];
    $("linea").textContent = linea;
  }

  // Los móviles solo dejan sonar audio justo después de tocar la pantalla. La respuesta llega segundos después,
  // así que en cada toque se «desbloquea» el reproductor con un sonido mudo; si aun así el móvil lo impide,
  // sale un botón grande para oírla.
  function silencioWav() {
    const n = 800, b = new ArrayBuffer(44 + n), v = new DataView(b);
    const txt = (o, s) => [...s].forEach((c, i) => v.setUint8(o + i, c.charCodeAt(0)));
    txt(0, "RIFF"); v.setUint32(4, 36 + n, true); txt(8, "WAVEfmt "); v.setUint32(16, 16, true);
    v.setUint16(20, 1, true); v.setUint16(22, 1, true); v.setUint32(24, 8000, true); v.setUint32(28, 8000, true);
    v.setUint16(32, 1, true); v.setUint16(34, 8, true); txt(36, "data"); v.setUint32(40, n, true);
    for (let i = 0; i < n; i++) v.setUint8(44 + i, 128);
    return URL.createObjectURL(new Blob([b], { type: "audio/wav" }));
  }
  const SILENCIO = silencioWav();
  let vozDesbloqueada = false;
  function desbloquear(alTerminar = false) {
    // nunca mientras se graba: en Android, sonar algo puede cortar el micrófono
    if (grabadora && !alTerminar) return;
    $("b-oir").hidden = true;
    reproductor.onended = null;  // que el sonido mudo no cambie la pantalla
    reproductor.muted = false;
    reproductor.src = SILENCIO;
    reproductor.play().catch(() => {});
    if (!vozDesbloqueada && "speechSynthesis" in window) {
      speechSynthesis.speak(new SpeechSynthesisUtterance(" "));
      vozDesbloqueada = true;
    }
  }

  function pedirToque() {
    estado("reposo", tr("m.toca_oir"));
    $("b-oir").hidden = false;
  }

  // La respuesta se oye (voz de Elvira que manda Nexo); si no hay audio, la voz del propio móvil
  function decir(r) {
    ultimo = r;
    $("b-repetir").disabled = false;
    $("dicho").textContent = r.texto;
    if (r.audio) {
      reproductor.pause();
      reproductor.src = conEquipo(r.audio);
      reproductor.onended = () => estado("reposo", tr("m.linea"));
      estado("hablando", tr("m.responde"));
      reproductor.play().catch(pedirToque);
      return;
    }
    hablar(r.texto);
  }

  function hablar(texto) {
    if (!("speechSynthesis" in window)) return estado("reposo", tr("m.linea"));
    speechSynthesis.cancel();
    const f = new SpeechSynthesisUtterance(texto);
    const voces = speechSynthesis.getVoices();
    const loc = window.textos.locale();
    f.voice = voces.find((v) => v.lang === loc) || voces.find((v) => v.lang.startsWith(window.textos.idioma())) || null;
    f.lang = f.voice ? f.voice.lang : loc;
    f.onend = f.onerror = () => estado("reposo", tr("m.linea"));
    estado("hablando", tr("m.responde"));
    speechSynthesis.speak(f);
  }

  function mostrar(d) {
    decir({ texto: d.respuesta, audio: d.audio || null });
    refrescar();
  }

  // Si Nexo está apagado o no hay conexión, la orden no se pierde: se guarda en el móvil y se reenvía sola
  // cada 5 s hasta que Nexo vuelva (como mucho 2 horas). Así no se pierde nada si se cierra Nexo.
  const PENDIENTES = "nexo-pendientes", HORAS_PENDIENTE = 2;
  function leerPendientes() {
    try { return JSON.parse(localStorage.getItem(PENDIENTES) || "[]").filter((x) => Date.now() - x.momento < HORAS_PENDIENTE * 3600e3); }
    catch (e) { return []; }
  }
  function guardarPendientes(l) { try { localStorage.setItem(PENDIENTES, JSON.stringify(l)); } catch (e) { /* lleno o sin almacenamiento */ } }
  async function guardarPendiente(ruta, cuerpo, tipo) {
    let datos = cuerpo;
    if (cuerpo instanceof Blob) {  // el audio se guarda como texto para que sobreviva aunque se cierre la página
      datos = await new Promise((ok) => { const fr = new FileReader(); fr.onload = () => ok(fr.result); fr.readAsDataURL(cuerpo); });
    }
    guardarPendientes([...leerPendientes(), { ruta, datos, tipo, audio: cuerpo instanceof Blob, momento: Date.now() }]);
  }
  let reenviando = false;
  async function reenviarPendientes() {
    const l = leerPendientes();
    if (!l.length || reenviando || ocupado) return;
    reenviando = true;
    try {
      const x = l[0];
      const cuerpo = x.audio ? await (await fetch(x.datos)).blob() : x.datos;
      const r = await fetch(x.ruta, { method: "POST", body: cuerpo, headers: { "Content-Type": x.tipo }, credentials: "same-origin" });
      if (!r.ok) return;
      guardarPendientes(leerPendientes().slice(1));
      const d = await r.json();
      d.respuesta = `${tr("m.hecho")} ${d.respuesta}`;
      mostrar(d, false);
    } catch (e) { /* sigue sin conexión: se reintenta */ } finally { reenviando = false; }
  }
  setInterval(reenviarPendientes, 5000);

  async function mandar(ruta, cuerpo, tipo) {
    ocupado = true;
    estado("pensando", tr("m.en_ello"));
    const inicio = Date.now();
    const guardar = async () => {
      if (Date.now() - inicio > 15000) {  // tardó mucho: Nexo estaba trabajando en ello, no se repite
        return mostrar({ respuesta: tr("m.sigue_aviso") }, true);
      }
      await guardarPendiente(ruta, cuerpo, tipo);
      mostrar({ respuesta: tr("m.apagado_guardo2") }, true);
    };
    try {
      const id = nuevaPeticion();
      let r;
      try {
        r = await fetch(ruta, { method: "POST", body: cuerpo, headers: { "Content-Type": tipo, "X-Peticion": id }, credentials: "same-origin" });
      } finally { enCurso.delete(id); }
      if (r.ok) atendida(id);
      if (r.status === 403) return mostrar({ respuesta: tr("m.no_vinculado") }, true);
      if (!r.ok) return await guardar();
      mostrar(await r.json(), false);
    } catch (e) {
      await guardar();
    } finally {
      ocupado = false;
    }
  }

  function tipoAudio() {
    for (const t of ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg;codecs=opus"]) {
      if (window.MediaRecorder && MediaRecorder.isTypeSupported(t)) return t;
    }
    return "";
  }

  async function empezar() {
    if (abriendo) return;  // el micrófono se está abriendo: los toques de más no cuentan
    abriendo = true;
    estado("escuchando", tr("m.abriendo_micro"));
    try { await abrirYGrabar(); } finally { abriendo = false; }
  }

  async function abrirYGrabar() {
    if (!navigator.mediaDevices || !window.MediaRecorder) {
      return mostrar({ respuesta: tr("m.sin_micro_nav") }, true);
    }
    // Primero callar lo que esté sonando y esperar un momento: en Android, si la respuesta se para justo cuando
    // se abre el micrófono, el micrófono se queda mudo a los 0,5 s. Sin cancelación de eco por lo mismo: activa el
    // «modo llamada» del móvil, que cambia el audio a mitad de grabación.
    reproductor.pause();
    if ("speechSynthesis" in window) speechSynthesis.cancel();
    await new Promise((r) => setTimeout(r, 300));
    let flujo;
    try {
      flujo = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: true, autoGainControl: true } });
    } catch (e) {
      estado("reposo", tr("m.linea"));
      return mostrar({ respuesta: tr("m.permiso_micro2") }, true);
    }
    const tipo = tipoAudio();
    grabadora = new MediaRecorder(flujo, tipo ? { mimeType: tipo } : undefined);
    trozos = [];
    grabadora.ondataavailable = (e) => e.data.size && trozos.push(e.data);
    grabadora.onstop = () => {
      flujo.getTracks().forEach((t) => t.stop());
      clearTimeout(corte);
      const blob = new Blob(trozos, { type: grabadora.mimeType || "audio/webm" });
      grabadora = null;
      // Grabación larga pero casi sin datos (opus ronda los 3 KB por segundo como mínimo): el micrófono se cortó
      const segundos = (Date.now() - inicioGrabacion) / 1000;
      if (cortado || (segundos > 2 && blob.size < segundos * 2500)) {
        cortado = false;
        return decir({ texto: tr("m.micro_cortado"), audio: null });
      }
      if (blob.size < 2000 || Date.now() - inicioGrabacion < MIN_MS) {
        return decir({ texto: tr("m.muy_corto"), audio: null });
      }
      mandar(destino("voz"), blob, blob.type);
    };
    // Si el micrófono se corta solo (otra app, una llamada…), avisar en vez de mandar un trozo vacío
    flujo.getAudioTracks().forEach((t) => {
      t.addEventListener("ended", () => { if (grabadora) cortado = true; parar(); });
      t.addEventListener("mute", () => { if (grabadora) cortado = true; parar(); });  // el móvil lo silencia
    });
    cortado = false;
    inicioGrabacion = Date.now();
    grabadora.start();
    corte = setTimeout(parar, MAX_SEGUNDOS * 1000);
    callar();
    estado("escuchando", tr("m.habla_toca"));
    if (navigator.vibrate) navigator.vibrate(40);
  }

  function parar() { if (grabadora && grabadora.state === "recording") grabadora.stop(); }

  $("b-nucleo").addEventListener("click", () => {
    if (ocupado) return;
    if (abriendo) return;
    if (grabadora) {
      if (Date.now() - inicioGrabacion < MIN_MS) return;  // toque de más justo al empezar
      parar();
      desbloquear(true);  // el toque de terminar deja preparado el sonido para la respuesta
    } else {
      empezar();
    }
  });
  function callar() {
    reproductor.pause();
    if ("speechSynthesis" in window) speechSynthesis.cancel();
    if (!grabadora && !ocupado) estado("reposo", tr("m.linea"));
  }
  $("b-repetir").onclick = () => { desbloquear(); if (ultimo.texto) decir(ultimo); };
  $("b-oir").onclick = () => {
    $("b-oir").hidden = true;
    estado("hablando", tr("m.responde"));
    if (!ultimo.audio) return hablar(ultimo.texto);
    if (!reproductor.src.endsWith(ultimo.audio)) reproductor.src = ultimo.audio;
    reproductor.onended = () => estado("reposo", tr("m.linea"));
    reproductor.play().catch(() => hablar(ultimo.texto));
  };
  $("b-callar").onclick = callar;

  $("f-escribir").addEventListener("submit", (e) => {
    e.preventDefault();
    const t = $("entrada").value.trim();
    desbloquear();
    if (!t || ocupado) return;
    $("entrada").value = "";
    mandar(destino("texto"), JSON.stringify({ texto: t }), "application/json");
  });

  // ----- avisos aunque el móvil esté en otra aplicación -----
  function b64aBytes(b64) {
    const s = atob((b64 + "===".slice((b64.length + 3) % 4)).replace(/-/g, "+").replace(/_/g, "/"));
    return Uint8Array.from(s, (c) => c.charCodeAt(0));
  }
  function estadoAvisos(si, texto) {
    $("avisar").dataset.estado = si ? "si" : "no";
    $("avisar-texto").textContent = texto;
  }
  async function apuntarAvisos(pedir) {
    if (!("serviceWorker" in navigator) || !("PushManager" in window) || !("Notification" in window)) {
      return estadoAvisos(false, tr("m.avisos_no_nav"));
    }
    try {
      const reg = await navigator.serviceWorker.register("sw.js", { scope: "/" });
      if (Notification.permission === "denied") {
        return estadoAvisos(false, tr("m.avisos_bloq"));
      }
      if (Notification.permission !== "granted") {
        if (!pedir) return;
        if (await Notification.requestPermission() !== "granted") return estadoAvisos(false, tr("m.avisos_sin_permiso"));
      }
      await navigator.serviceWorker.ready;
      let sub = await reg.pushManager.getSubscription();
      if (!sub) {
        const { clave } = await (await fetch("push/clave", { credentials: "same-origin" })).json();
        sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64aBytes(clave) });
      }
      const r = await fetch("push/alta", { method: "POST", body: JSON.stringify(sub), credentials: "same-origin",
        headers: { "Content-Type": "application/json" } });
      if (!r.ok) throw new Error("alta");
      estadoAvisos(true, tr("m.avisos_ok"));
    } catch (e) {
      estadoAvisos(false, tr("m.avisos_error"));
    }
  }
  $("b-avisos").onclick = () => { desbloquear(); apuntarAvisos(true); };
  apuntarAvisos(false);

  // Al tocar el aviso se abre Nexo: leer lo último que ha dicho VS Code
  async function leerUltimaDeVscode() {
    ponerVista("vscode");
    try {
      const e = await (await fetch("estado", { credentials: "same-origin" })).json();
      const ult = ((e.vscode && e.vscode.eventos) || []).filter((x) => x.tipo === "claude").pop();
      if (ult) {
        ultimo = { texto: ult.texto.replace(/[*`#|>_]+/g, " ").replace(/\s+/g, " ").trim(), audio: null };
        $("b-repetir").disabled = false;
        pedirToque();  // el móvil solo deja sonar tras un toque: botón grande para oírla
      }
    } catch (err) { /* sin conexión */ }
  }
  if (location.hash === "#leer") { history.replaceState(null, "", "/"); leerUltimaDeVscode(); }
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.addEventListener("message", (ev) => { if (ev.data && ev.data.tipo === "leer") leerUltimaDeVscode(); });
  }

  if ("speechSynthesis" in window) speechSynthesis.getVoices();
  estado("reposo", tr("m.linea"));
  refrescar(); setInterval(refrescar, 3000);
  setInterval(mirarAvisos, 5000);
  setTimeout(mirarAvisos, 1200);  // al volver a la aplicación, recoger enseguida lo que se contestó mientras tanto
  document.addEventListener("visibilitychange", () => { if (!document.hidden) { mirarAvisos(); refrescar(); } });
})();
