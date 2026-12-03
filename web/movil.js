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
  // Gráfico de rosca con su leyenda: partes = [{n, clase, txt}]. Solo cuenta lo que hay, nada inventado.
  function rosca(caja, titulo, partes) {
    const total = partes.reduce((s, x) => s + x.n, 0);
    caja.hidden = !total; caja.replaceChildren(); if (!total) return;
    const ns = "http://www.w3.org/2000/svg", svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", "0 0 120 120"); svg.setAttribute("aria-hidden", "true"); svg.classList.add("rosca");
    const pista = document.createElementNS(ns, "circle");
    for (const [k, v] of [["cx", 60], ["cy", 60], ["r", 46]]) pista.setAttribute(k, v);
    pista.setAttribute("class", "pista"); svg.appendChild(pista);
    let hecho = 0;
    for (const x of partes) {
      if (!x.n) continue;
      const c = document.createElementNS(ns, "circle");
      for (const [k, v] of [["cx", 60], ["cy", 60], ["r", 46], ["pathLength", 100]]) c.setAttribute(k, v);
      const largo = (x.n / total) * 100, hueco = partes.filter((y) => y.n).length > 1 ? 1.2 : 0;
      c.setAttribute("class", `trozo ${x.clase}`);
      c.style.strokeDasharray = `${Math.max(0, largo - hueco)} ${100 - Math.max(0, largo - hueco)}`;
      c.style.strokeDashoffset = `${-hecho}`; hecho += largo; svg.appendChild(c);
    }
    const centro = document.createElement("span"); centro.className = "rosca-centro";
    const nb = document.createElement("b"); nb.textContent = total;
    const nt = document.createElement("span"); nt.textContent = titulo; centro.append(nb, nt);
    const dibujo = document.createElement("div"); dibujo.className = "rosca-dibujo"; dibujo.append(svg, centro);
    const ley = document.createElement("ul"); ley.className = "rosca-leyenda";
    for (const x of partes) {
      if (!x.n) continue;
      const li = document.createElement("li"); li.className = x.clase;
      const i = document.createElement("i"), t = document.createElement("span"), n = document.createElement("b");
      t.textContent = x.txt; n.textContent = x.n; li.append(i, t, n); ley.appendChild(li);
    }
    caja.append(dibujo, ley);
  }
  function fila(lista, textoIzq, textoDer, niv) {
    const li = document.createElement("li");
    const a = document.createElement("span"); a.textContent = textoIzq;
    const b = document.createElement("b"); b.textContent = textoDer;
    li.append(a, b); if (niv) li.dataset.nivel = niv; lista.appendChild(li);
  }

  // ----- pestañas: VS Code (lo que se dice va a VS Code), Pantalla y Ordenadores -----
  // «nexo» ya no es pestaña: es la ficha del ordenador principal, que se abre desde Ordenadores
  let vista = "vscode";
  let listaEquipos = [];
  // Otros ordenadores Linux (por SSH, sin NexoControl): su ficha; lo que se dice va a VS Code con su contexto
  let listaOficina = [], pc = null;
  // Otros ordenadores: en su pestaña, lo que se dice y los datos van a ese PC (este hace de puente)
  let equipo = null, equipoNombre = "";
  const PC = document.body.classList.contains("modo-pc");  // en el PC se ve todo a la vez (pc.js)
  const ve = (v) => PC || vista === v;
  // en el PC la ventana cuenta como abierta aunque la tape VS Code: así el Lector se calla y habla solo Nexo
  const aLaVista = () => PC || document.visibilityState === "visible";
  const fetchOriginal = window.fetch.bind(window);
  const RUTAS_EQUIPO = /^(estado|texto|voz)(\?|$)|^audio\//;
  const conEquipo = (u) => (equipo && typeof u === "string" && RUTAS_EQUIPO.test(u)) ? `equipo/${encodeURIComponent(equipo)}/${u}` : u;
  window.fetch = (u, o) => fetchOriginal(conEquipo(u), o);
  try { const g = localStorage.getItem("nexo-vista"); if (["vscode", "ia", "pantalla", "ordenadores", "nexo", "gastos"].includes(g) || /^(equipo|pc):/.test(g || "")) vista = g; } catch (e) { /* nada */ }
  function ponerVista(v) {
    const datoEq = v.startsWith("equipo:") ? listaEquipos.find((x) => `equipo:${x.id}` === v) : null;
    if (v.startsWith("equipo:") && !datoEq) v = "ordenadores";  // un ordenador que ya no está
    const esPc = /^pc:[a-z0-9-]{1,40}$/.test(v);
    if (!["vscode", "ia", "pantalla", "ordenadores", "nexo", "gastos"].includes(v) && !datoEq && !esPc) v = "vscode";
    if (PC && v === "pantalla") v = "vscode";  // en el PC no hay apartado Pantalla
    vista = v;
    equipo = datoEq ? datoEq.id : null;
    pc = esPc ? v.slice(3) : null;
    const datoPc = pc ? listaOficina.find((x) => x.id === pc) : null;
    equipoNombre = datoEq ? datoEq.nombre : pc ? (datoPc ? datoPc.nombre : pc) : "";
    document.querySelector(".barra .marca").textContent = equipoNombre || (v === "nexo" ? tr("m.principal") : "Nexo");
    document.body.dataset.vista = equipo ? "nexo" : pc ? "pc" : v;
    if (pc) { $("pc-nombre").textContent = equipoNombre; setTimeout(refrescar, 0); }
    document.body.dataset.equipo = equipo || "";
    if (v === "ordenadores") setTimeout(actualizarMosaico, 0);
    if (v === "gastos") setTimeout(pintarGastos, 0);
    if (v === "ia") setTimeout(() => { plegarVisor(false); cargarIA(); cargarWa(); }, 0);
    const enDock = (v === "nexo" || equipo || pc) ? "ordenadores" : v;  // la ficha de un PC cuelga de Ordenadores
    document.querySelectorAll(".muelle .icono").forEach((b) => b.setAttribute("aria-pressed", b.dataset.vista === enDock ? "true" : "false"));
    try { localStorage.setItem("nexo-vista", v); } catch (e) { /* nada */ }
    $("b-nucleo").setAttribute("aria-label", pc ? tr("m.pc_hablar", { n: equipoNombre }) : tr(v === "vscode" ? "m.hablar_vscode" : v === "ia" ? "ia.hablar" : "m.hablar_nexo"));
    $("entrada").placeholder = pc ? tr("m.pc_ph", { n: equipoNombre }) : tr(v === "vscode" ? "m.ph_vscode" : v === "ia" ? "ia.ph" : "m.ph");
    setTimeout(() => {  // tras cargar todo el código
      if (v === "pantalla") { ajustar(); abrirPantalla(); pedirCandado(); } else { cerrarPantalla(); soltarCandado(); }
    }, 0);
  }

  // ----- pantalla del ordenador en directo -----
  let wsP = null, urlImagen = null, zoom = 1, derecho = false;
  function abrirPantalla() {
    if (wsP || document.hidden) return;
    $("visor-estado").hidden = false; $("visor-estado").textContent = tr("m.pc_conectando");
    wsP = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/pantalla/ws`);
    wsP.binaryType = "blob";
    wsP.addEventListener("open", () => {
      mandarP({ tipo: "info" });  // cuántas pantallas tiene el ordenador
      if (enTrackpad) mandarP({ tipo: "puntero", si: true });
      if (compartiendo) { $("trackpad").hidden = false; mandarP({ tipo: "modo", trackpad: true }); }
    });
    wsP.onmessage = (ev) => {
      if (typeof ev.data === "string") {
        try { const d = JSON.parse(ev.data); if (d.tipo === "info") { pantallas = d.pantallas || 1; pantallaActual = d.actual || 1; pintarMonitor(); } } catch (e) { /* nada */ }
        return;
      }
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
  // Micro del menú de Pantalla: tocar = empieza a escuchar; tocar otra vez = se lo manda a Nexo (órdenes e IA gratis)
  const MAX_GRABACION_MS = 60000;
  const SVG_MICRO = '<svg viewBox="0 0 48 48" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="3.5" stroke-linecap="round" style="width:55%;height:55%;display:block;margin:auto"><rect x="18" y="6" width="12" height="23" rx="6"/><path d="M11 23a13 13 0 0 0 26 0M24 36v6"/></svg>';
  let micro = null, burbujaT = 0;
  function burbuja(html) {
    $("burbuja").innerHTML = html; $("burbuja").hidden = false;
    clearTimeout(burbujaT); burbujaT = setTimeout(() => { $("burbuja").hidden = true; }, 9000);
  }
  async function mandarFrase(blob) {
    burbuja(tr("m.enviando"));
    const inicio = Date.now();
    try {
      const id = nuevaPeticion();
      const r = await fetch("voz?destino=pantalla", { method: "POST", body: blob, headers: { "Content-Type": blob.type, "X-Peticion": id }, credentials: "same-origin" });
      enCurso.delete(id);
      if (r.ok) atendida(id);
      if (!r.ok && Date.now() - inicio > 15000) return burbuja(tr("m.sigue"));
      if (!r.ok) { await guardarPendiente("voz?destino=pantalla", blob, blob.type); return burbuja(tr("m.apagado_guardo")); }
      const d = await r.json();
      if (!d.oido) return burbuja(tr("m.no_entendi"));
      const esc = (t) => String(t).replace(/[&<>]/g, (x) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[x]));
      burbuja(`<b>${esc(tr("conv.tu"))}:</b> ${esc(d.oido)}<br><b>Nexo:</b> ${esc(d.respuesta)}`);
      decir({ texto: d.respuesta, audio: d.audio || null });
    } catch (e) {
      if (Date.now() - inicio > 15000) return burbuja(tr("m.sigue"));
      await guardarPendiente("voz?destino=pantalla", blob, blob.type);
      burbuja(tr("m.sin_conexion_guardo"));
    }
  }
  function marcarMicro(si) {
    $("b-micro").setAttribute("aria-pressed", si ? "true" : "false");
    $("t-micro").textContent = si ? tr("m.enviar") : tr("m.micro");
    const f = $("b-herramientas");
    f.dataset.micro = si ? "si" : "no";
    f.innerHTML = si ? SVG_MICRO : "⋯";
    f.setAttribute("aria-label", si ? tr("m.enviar_aria") : tr("m.menu"));
  }
  async function encenderMicro() {
    try {
      const flujo = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
      const tipo = tipoAudio();
      const rec = new MediaRecorder(flujo, tipo ? { mimeType: tipo } : undefined);
      const m = { flujo, rec, trozos: [], inicio: Date.now(), enviar: false };
      rec.ondataavailable = (e) => e.data.size && m.trozos.push(e.data);
      rec.onstop = () => {
        flujo.getTracks().forEach((t) => t.stop());
        if (m.enviar && Date.now() - m.inicio > 500) mandarFrase(new Blob(m.trozos, { type: rec.mimeType || "audio/webm" }));
      };
      micro = m;
      rec.start();
      m.reloj = setTimeout(() => apagarMicro(true), MAX_GRABACION_MS);
      marcarMicro(true); cerrarMenu();
      if (navigator.vibrate) navigator.vibrate(20);
      burbuja(tr("m.escucho_toca"));
    } catch (e) {
      burbuja(tr("m.permiso_micro"));
    }
  }
  function apagarMicro(enviar = false) {
    if (!micro) return;
    const m = micro; micro = null;
    clearTimeout(m.reloj);
    m.enviar = enviar;
    if (m.rec.state === "recording") m.rec.stop(); else m.flujo.getTracks().forEach((t) => t.stop());
    marcarMicro(false);
    if (!enviar) burbuja(tr("m.micro_apagado"));
  }
  $("b-micro").onclick = () => { desbloquear(); if (micro) apagarMicro(true); else encenderMicro(); };
  document.addEventListener("visibilitychange", () => { if (document.hidden) apagarMicro(false); });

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

  // Gestos del trackpad (el de la tele y el de encima de la imagen, que puede ir girada 90°)
  function acelerar(d, dt) {  // más rápido el dedo, más lejos va el ratón (como un trackpad de portátil)
    const v = Math.abs(d) / Math.max(dt, 8);
    return d * (1.6 + Math.min(v * 2.2, 3.4)) * velocidad;
  }
  function gestos(zona, girado) {
  const dedos = new Map();
  let gesto = null, pendienteX = 0, pendienteY = 0, enviarMov = false, ultimoToque = 0, toqueSimple = null;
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
      const ax = acelerar(dx, dt), ay = acelerar(dy, dt);
      if (girado()) { pendienteX += ay; pendienteY -= ax; } else { pendienteX += ax; pendienteY += ay; }  // imagen girada: el dedo sigue a la flecha
      if (!enviarMov) { enviarMov = true; requestAnimationFrame(vaciarMovimiento); }
    } else if (gesto.tipo === "dos") {
      gesto.acumulado += (girado() ? -dx : dy) / 2;  // cada dedo cuenta la mitad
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
  }
  gestos($("tp-zona"), () => false);
  gestos($("tp-capa"), () => giro !== 0);

  // Menú de la pantalla: Micro, Teclado, Tele, Ajustes y Salir (como la barra de inicio)
  function menuInicio() {
    $("inicio-menu").hidden = false; $("cabecera-menu").hidden = true;
    document.querySelectorAll(".apartado").forEach((s) => { s.hidden = true; });
  }
  function abrirApartado(clave) {
    $("inicio-menu").hidden = true; $("cabecera-menu").hidden = false;
    $("titulo-menu").textContent = tr("m.ajustes");
    document.querySelectorAll(".apartado").forEach((s) => { s.hidden = s.id !== `ap-${clave}`; });
  }
  function cerrarMenu() { $("herramientas").hidden = true; $("b-herramientas").setAttribute("aria-expanded", "false"); }
  document.querySelectorAll("[data-abre]").forEach((b) => { b.onclick = () => abrirApartado(b.dataset.abre); });
  $("b-volver").onclick = menuInicio;
  menuInicio();
  $("b-herramientas").onclick = () => {
    if (micro) { apagarMicro(true); return; }  // grabando: la bolita también envía
    const ver = $("herramientas").hidden;
    if (ver) menuInicio();
    $("herramientas").hidden = !ver;
    $("b-herramientas").setAttribute("aria-expanded", ver ? "true" : "false");
  };

  // Teclado: el móvil hace de trackpad encima de la imagen y sale un teclado de cristal que se sube y se baja
  let enTrackpad = false;
  function ponerTeclado(si) {
    enTrackpad = si;
    document.body.classList.toggle("modo-trackpad", si);
    $("tp-capa").hidden = !si; $("teclado-capa").hidden = !si;
    $("b-teclado").setAttribute("aria-pressed", si ? "true" : "false");
    mandarP({ tipo: "puntero", si });
    if (si) { $("teclado-capa").dataset.abierto = "si"; cerrarMenu(); }
  }
  $("b-teclado").onclick = () => ponerTeclado(!enTrackpad);
  $("tc-cerrar").onclick = () => ponerTeclado(false);
  $("tc-asa").onclick = () => { const t = $("teclado-capa"); t.dataset.abierto = t.dataset.abierto === "si" ? "no" : "si"; };
  const FILAS = {
    letras: [["q", "w", "e", "r", "t", "y", "u", "i", "o", "p"], ["a", "s", "d", "f", "g", "h", "j", "k", "l", "ñ"],
      ["⇧", "z", "x", "c", "v", "b", "n", "m", "⌫"], ["123", ",", "espacio", ".", "⏎"]],
    numeros: [["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"], ["-", "/", ":", ";", "(", ")", "€", "&", "@", "\""],
      ["#+=", "á", "é", "í", "ó", "ú", "?", "!", "⌫"], ["abc", "'", "espacio", "ñ", "⏎"]],
    simbolos: [["[", "]", "{", "}", "#", "%", "^", "*", "+", "="], ["_", "\\", "|", "~", "<", ">", "$", "¿", "¡", "ü"],
      ["123", "·", "…", "«", "»", "`", "´", "⌫"], ["abc", ",", "espacio", ".", "⏎"]],
  };
  const EXTRA = [["Esc", "esc"], ["Tab", "tab"], ["←", "left"], ["↑", "up"], ["↓", "down"], ["→", "right"], ["⧉", "alt+tab"]];
  const NOMBRE_TECLA = { "⇧": "m.tk.mayus", "⌫": "m.borrar", "⏎": "m.intro", "⧉": "m.cambiar_ventana", "←": "m.tk.izq", "→": "m.tk.der", "↑": "m.tk.arriba", "↓": "m.tk.abajo" };
  let capaTeclado = "letras", mayus = false;
  function teclaBoton(texto, accion) {
    const b = document.createElement("button");
    b.type = "button"; b.className = "tc-tecla"; b.textContent = texto === "espacio" ? tr("m.espacio") : texto;
    if (NOMBRE_TECLA[texto]) b.setAttribute("aria-label", tr(NOMBRE_TECLA[texto]));
    b.addEventListener("pointerdown", (e) => { e.preventDefault(); b.dataset.pulsada = "si"; if (navigator.vibrate) navigator.vibrate(8); accion(); });
    const fin = () => { b.dataset.pulsada = "no"; };
    b.addEventListener("pointerup", fin); b.addEventListener("pointerleave", fin); b.addEventListener("pointercancel", fin);
    return b;
  }
  function pintarTeclado() {
    const caja = $("tc-teclas");
    caja.replaceChildren();
    const extra = document.createElement("div"); extra.className = "tc-fila tc-extra";
    for (const [et, t] of EXTRA) extra.appendChild(teclaBoton(et, () => mandarP({ tipo: "tecla", tecla: t })));
    caja.appendChild(extra);
    for (const f of FILAS[capaTeclado]) {
      const fila = document.createElement("div"); fila.className = "tc-fila";
      for (const k of f) {
        let b;
        if (k === "⇧") { b = teclaBoton(k, () => { mayus = !mayus; pintarTeclado(); }); b.setAttribute("aria-pressed", mayus ? "true" : "false"); }
        else if (k === "⌫") b = teclaBoton(k, () => mandarP({ tipo: "tecla", tecla: "backspace" }));
        else if (k === "⏎") b = teclaBoton(k, () => mandarP({ tipo: "tecla", tecla: "enter" }));
        else if (k === "espacio") { b = teclaBoton(k, () => mandarP({ tipo: "escribir", texto: " " })); b.classList.add("espacio"); }
        else if (k === "123" || k === "abc" || k === "#+=") b = teclaBoton(k, () => { capaTeclado = k === "abc" ? "letras" : k === "123" ? "numeros" : "simbolos"; pintarTeclado(); });
        else {
          const c = mayus ? k.toUpperCase() : k;
          b = teclaBoton(c, () => { mandarP({ tipo: "escribir", texto: c }); if (mayus) { mayus = false; pintarTeclado(); } });
        }
        if (["⇧", "⌫", "⏎", "123", "abc", "#+="].includes(k)) b.classList.add("ancha");
        fila.appendChild(b);
      }
      caja.appendChild(fila);
    }
  }
  pintarTeclado();

  // Ajustes
  $("b-nitido").onclick = () => {
    const alta = $("b-nitido").getAttribute("aria-pressed") !== "true";
    $("b-nitido").setAttribute("aria-pressed", alta ? "true" : "false");
    mandarP({ tipo: "calidad", alta });
  };
  let pantallas = 1, pantallaActual = 1;
  function pintarMonitor() {
    $("t-monitor").textContent = pantallas > 1 ? tr("m.pantalla_n", { n: pantallaActual, total: pantallas }) : tr("m.una_pantalla");
    $("b-monitor").disabled = pantallas < 2;
  }
  $("b-monitor").onclick = () => mandarP({ tipo: "monitor", n: pantallaActual % pantallas + 1 });
  pintarMonitor();
  let candado = null, despierto = !!leerLS("nexo-despierto", false);
  async function pedirCandado() {
    if (!despierto || candado || !("wakeLock" in navigator) || document.hidden || vista !== "pantalla") return;
    try { candado = await navigator.wakeLock.request("screen"); candado.addEventListener("release", () => { candado = null; }); } catch (e) { candado = null; }
  }
  function soltarCandado() { if (candado) { candado.release().catch(() => {}); candado = null; } }
  $("b-despierto").onclick = async () => {
    despierto = !despierto; guardarLS("nexo-despierto", despierto);
    $("b-despierto").setAttribute("aria-pressed", despierto ? "true" : "false");
    if (despierto) { await pedirCandado(); if (!candado) burbuja(tr("m.sin_candado")); }
    else soltarCandado();
  };
  $("b-despierto").setAttribute("aria-pressed", despierto ? "true" : "false");
  document.addEventListener("visibilitychange", () => { if (!document.hidden) pedirCandado(); });
  let velocidad = Number(leerLS("nexo-velocidad", 1)) || 1;
  $("velocidad").value = String(velocidad);
  $("velocidad").oninput = () => { velocidad = Number($("velocidad").value) || 1; guardarLS("nexo-velocidad", velocidad); };

  // Salir: a la pantalla de Nexo, en vertical
  $("b-salir").onclick = async () => {
    apagarMicro(false); ponerTeclado(false); cerrarMenu(); soltarCandado();
    document.body.classList.remove("modo-tele");
    if (document.fullscreenElement) { try { await document.exitFullscreen(); } catch (e) { /* nada */ } }
    try { screen.orientation.unlock(); } catch (e) { /* nada */ }
    ponerVista("vscode");
  };
  document.querySelectorAll(".muelle .icono").forEach((b) => { b.onclick = () => ponerVista(b.dataset.vista); });
  const vistaGuardada = vista;  // la de un ordenador se pone cuando llega su pestaña
  ponerVista(vista.startsWith("equipo:") ? "ordenadores" : vista);
  $("b-volver-pcs").onclick = () => ponerVista("ordenadores");
  $("b-volver-pc").onclick = () => ponerVista("ordenadores");
  // Añadir o quitar ordenadores desde el móvil (se comprueba que contestan antes de guardarlos)
  function abrirEquipos(lista) {
    $("eq-estado").textContent = "";
    const ul = $("eq-lista"); ul.innerHTML = "";
    for (const e of lista) {
      const li = document.createElement("li"), q = document.createElement("button");
      li.textContent = e.nombre; q.className = "boton"; q.type = "button"; q.textContent = tr("eq.quitar");
      q.onclick = async () => {
        await fetchOriginal("equipos/quitar", { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ id: e.id }) });
        if (vista === `equipo:${e.id}`) ponerVista("ordenadores");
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
  // Pestaña Ordenadores: un recuadro por ordenador con su gráfico; crece con cada uno que se añade
  const medidas = {};  // vista -> {cpu, ram, temp, hist: [{t, cpu, temp}], estado, frase}
  function apuntarMedida(v, cpu, ram, temp, estado, frase) {
    const m = medidas[v] || (medidas[v] = { hist: [] });
    Object.assign(m, { cpu, ram, temp, estado, frase });
    if (cpu != null) { m.hist.push({ t: Date.now() / 1000, cpu, temp }); if (m.hist.length > 60) m.hist.shift(); }
  }
  function miniGrafico(svg, hist) {
    const ns = "http://www.w3.org/2000/svg", W = 100, H = 36;
    svg.replaceChildren();
    if (hist.length < 2) return;
    const t0 = hist[0].t, t1 = hist[hist.length - 1].t;
    for (const [k, cls] of [["cpu", "g-cpu"], ["temp", "g-temp"]]) {
      const pts = hist.filter((h) => h[k] != null)
        .map((h) => `${((h.t - t0) / ((t1 - t0) || 1) * W).toFixed(1)},${(H - Math.min(100, h[k]) * H / 100).toFixed(1)}`);
      if (pts.length < 2) continue;
      const pl = document.createElementNS(ns, "polyline"); pl.setAttribute("class", cls); pl.setAttribute("points", pts.join(" "));
      svg.appendChild(pl);
    }
  }
  function pintarOrdenadores() {
    const ul = $("lista-pcs"); ul.replaceChildren();
    const todos = [{ vista: "nexo", nombre: tr("o.principal") }]
      .concat(listaOficina.map((o) => ({ vista: `pc:${o.id}`, nombre: o.nombre })))
      .concat(listaEquipos.map((e) => ({ vista: `equipo:${e.id}`, nombre: e.nombre, id: e.id })));
    for (const pc of todos) {
      const m = medidas[pc.vista] || { hist: [] };
      const estado = (pc.id && apagados.has(pc.id)) ? "apagado" : (m.estado || "reposo");
      const li = document.createElement("li"), b = document.createElement("button");
      b.type = "button"; b.className = "pc-recuadro"; b.dataset.vista = pc.vista; b.dataset.estado = estado;
      b.innerHTML = '<span class="pc-cab"><i class="punto" aria-hidden="true"></i><b class="nombre-pc"></b></span>'
        + '<span class="pc-barras"></span><span class="pc-que"></span>';
      b.querySelector(".nombre-pc").textContent = pc.nombre;
      const apag = estado === "apagado";
      const barras = b.querySelector(".pc-barras");
      for (const [et, v, txt, alto, muy] of [[tr("o.temp"), m.temp, (x) => `${Math.round(x)}°`, 75, 85],
        [tr("o.cpu"), m.cpu, (x) => `${Math.round(x)}%`, 80, 95], [tr("o.ram"), m.ram, (x) => `${Math.round(x)}%`, 80, 90]]) {
        const fila_ = document.createElement("span"); fila_.className = "pc-barra";
        const e_ = document.createElement("span"); e_.textContent = et;
        const me = document.createElement("meter"); me.min = 0; me.max = 100; me.low = alto; me.high = muy; me.optimum = 0;
        me.value = !apag && v != null ? Math.min(100, v) : 0;
        const n_ = document.createElement("b"); n_.textContent = !apag && v != null ? txt(v) : "--";
        fila_.append(e_, me, n_); barras.appendChild(fila_);
      }
      b.querySelector(".pc-que").textContent = apag ? tr("o.apagado") : (m.frase || tr(estado === "trabajando" ? "o.trabajando" : "o.reposo"));
      b.onclick = () => ponerVista(pc.vista);
      li.appendChild(b); ul.appendChild(li);
    }
    const li = document.createElement("li"), b = document.createElement("button");
    b.type = "button"; b.className = "pc-recuadro anadir";
    b.innerHTML = '<span class="mas" aria-hidden="true">+</span><span class="pc-que"></span>';
    b.querySelector(".pc-que").textContent = tr("o.anadir");
    b.onclick = () => abrirEquipos(listaEquipos);
    li.appendChild(b); ul.appendChild(li);
  }
  function medirDeEstado(v, e) {
    const d = e.datos || {}, t = d.temperaturas || {};
    const trabajando = (e.en_curso > 0) || !!(e.vscode && e.vscode.trabajando);
    apuntarMedida(v, d.cpu_uso, d.ram_uso, t.reciente ? t.cpu : null, trabajando ? "trabajando" : "reposo", "");
  }
  async function actualizarMosaico() {
    const tareas = [cargarOficina(), (async () => {
      try { const r = await fetchOriginal("estado", { credentials: "same-origin" }); if (r.ok) medirDeEstado("nexo", await r.json()); } catch (e) { /* nada */ }
    })()];
    for (const eq of listaEquipos) {
      tareas.push((async () => {
        try {
          const r = await fetchOriginal(`equipo/${eq.id}/estado`, { credentials: "same-origin" });
          if (r.ok) { apagados.delete(eq.id); medirDeEstado(`equipo:${eq.id}`, await r.json()); } else apagados.add(eq.id);
        } catch (e) { apagados.add(eq.id); }
      })());
    }
    await Promise.all(tareas);
    for (const o of listaOficina) {
      const m = medidas[`pc:${o.id}`] || (medidas[`pc:${o.id}`] = { hist: [] });
      m.hist = (o.historial || []).map((h) => ({ t: h.t, cpu: h.cpu, temp: h.temp }));
      Object.assign(m, { cpu: o.cpu, ram: o.ram, temp: o.temp, estado: !o.encendido ? "apagado" : o.trabajando ? "trabajando" : "reposo", frase: o.frase });
    }
    pintarOrdenadores();
  }
  setInterval(() => { if (ve("ordenadores") && !document.hidden) actualizarMosaico(); }, 10000);
  const apagados = new Set();
  pintarOrdenadores();
  (async () => {
    try {
      listaEquipos = await (await fetchOriginal("equipos", { credentials: "same-origin" })).json();
      pintarOrdenadores();
      const g = vistaGuardada;
      if (g && g.startsWith("equipo:") && listaEquipos.some((x) => `equipo:${x.id}` === g)) ponerVista(g);
    } catch (er) { /* sin otros ordenadores */ }
  })();

  // ----- pestaña Gastos: saldos reales de cada servicio; nada inventado -----
  function cifraGasto(v, unidad) {
    if (v == null) return "--";
    if (unidad === "usd") return `${v.toFixed(2)} $`;
    if (unidad === "caracteres") return `${Math.round(v).toLocaleString()} car.`;
    return `${Math.round(v * 100) / 100} ${tr(`g.u_${unidad}`)}`;
  }
  async function pintarGastos() {
    try {
      const [rg, re_] = await Promise.all([fetchOriginal("gastos", { credentials: "same-origin" }), fetchOriginal("estado", { credentials: "same-origin" })]);
      const g = await rg.json(), e = re_.ok ? await re_.json() : {};
      const u = (e.vscode && e.vscode.uso) || {};
      medidor("g2-sesion", u.sesion); medidor("g2-semana", u.semana);
      const sv = g.servicios || [], cuenta = (f) => sv.filter(f).length;
      rosca($("g-resumen"), tr("g.r_titulo"), [
        { n: cuenta((x) => x.estado === "medido" && x.saldo > 0), clase: "r-bien", txt: tr("g.r_saldo") },
        { n: cuenta((x) => x.estado === "medido" && !(x.saldo > 0)), clase: "r-grave", txt: tr("g.r_cero") },
        { n: cuenta((x) => x.estado === "sin_contador"), clase: "r-gratis", txt: tr("g.r_gratis") },
        { n: cuenta((x) => x.estado === "sin_permiso"), clase: "r-aviso", txt: tr("g.r_sin_permiso") },
        { n: cuenta((x) => x.estado === "error"), clase: "r-apagado", txt: tr("g.r_error") }]);
      const ul = $("g-servicios"); ul.replaceChildren();
      for (const x of g.servicios || []) {
        const li = document.createElement("li"); li.className = "tarjeta g-servicio"; li.dataset.estado = x.estado;
        const n = document.createElement("span"); n.className = "g-nombre"; n.textContent = x.nombre;
        const sa = document.createElement("span"); sa.className = "g-saldo";
        const pa = document.createElement("span"); pa.className = "g-para"; pa.textContent = tr(`g.para_${x.para}`);
        const de = document.createElement("span"); de.className = "g-detalle";
        if (x.estado === "medido") {
          sa.textContent = cifraGasto(x.saldo, x.unidad);
          li.dataset.bajo = x.saldo <= 0 ? "si" : "no";
          const partes = [tr("g.saldo")];
          if (x.gastado_7 != null) partes.push(tr("g.gastado", { s: cifraGasto(x.gastado_7, x.unidad), m: cifraGasto(x.gastado_30, x.unidad) }));
          else partes.push(tr("g.midiendo"));
          de.textContent = partes.join(" · ");
          if (x.gastado_30 != null) {  // de lo que había hace 30 días, cuánto se ha ido
            const base = x.gastado_30 + Math.max(0, x.saldo), p = base > 0 ? Math.round((x.gastado_30 / base) * 100) : 0;
            const ba = document.createElement("span"); ba.className = "g-barra"; ba.title = `${tr("g.gasto30")}: ${p} %`;
            const i = document.createElement("i"); i.style.width = `${p}%`; ba.appendChild(i);
            li.append(n, sa, pa, de, ba); ul.appendChild(li); continue;
          }
        } else {
          sa.textContent = "--";
          de.textContent = tr(`g.${x.estado}`);
        }
        li.append(n, sa, pa, de); ul.appendChild(li);
      }
      const fj = $("g-fijos"); fj.replaceChildren();
      const SIMBOLO = { EUR: "€", USD: "$", BRL: "R$" };
      for (const f of g.fijos || []) {
        const cifra = f.importe == null ? tr("g.sin_dato")
          : `${f.importe.toFixed(2)} ${SIMBOLO[f.moneda] || f.moneda} ${tr(f.periodo === "año" ? "g.al_ano" : "g.al_mes")}`;
        fila(fj, f.nombre, cifra);
        if (f.nota) { const li = document.createElement("li"); li.className = "g-nota"; li.textContent = f.nota; fj.appendChild(li); }
      }
      if (!(g.fijos || []).length) fila(fj, tr("g.sin_fijos"), "");
      $("g-nota").textContent = g.momento ? tr("g.leido", { h: new Date(g.momento * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) }) : tr("g.cargando");
    } catch (er) { $("g-nota").textContent = tr("g.sin_conexion"); }
  }
  $("g-actualizar").onclick = pintarGastos;

  // ---- Servicio técnico (dentro de Servicios): el asistente automático de este PC ----
  const st = { abierto: false, reloj: null, espera: null };
  function stEstado(clave) { const e = $("st-estado"); e.hidden = !clave; e.textContent = clave ? tr(clave) : ""; }
  function stPintar(mensajes, pensando) {
    const ol = $("st-mensajes");
    clearTimeout(st.espera);
    if (pensando) st.espera = setTimeout(stCargar, 2500);  // el asistente está escribiendo: mirar enseguida otra vez
    if (!mensajes.length && !pensando) {
      const li = document.createElement("li"); li.className = "st-vacio"; li.textContent = tr("st.vacio");
      ol.replaceChildren(li); return;
    }
    ol.replaceChildren(...mensajes.map((m) => {
      const li = document.createElement("li"); li.className = m.de === "cliente" ? "st-yo" : "st-ellos st-bot";
      const quien = document.createElement("b"); quien.textContent = tr(m.de === "cliente" ? "st.yo" : "st.bot");
      const texto = document.createElement("p"); texto.textContent = m.texto;  // nunca como HTML
      const hora = document.createElement("time");
      if (m.momento) hora.textContent = new Date(m.momento * 1000).toLocaleString([], { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
      li.append(quien, texto, hora); return li;
    }));
    if (pensando) {
      const li = document.createElement("li"); li.className = "st-ellos st-bot st-pensando";
      const quien = document.createElement("b"); quien.textContent = tr("st.bot");
      const texto = document.createElement("p"); texto.textContent = tr("st.pensando");
      li.append(quien, texto); ol.append(li);
    }
    ol.scrollTop = ol.scrollHeight;
  }
  async function stCargar() {
    try {
      const r = await fetch("soporte/chat", { credentials: "same-origin" });
      if (!r.ok) throw new Error(r.status);
      const d = await r.json();
      stPintar(d.mensajes || [], d.pensando); stEstado("");
    } catch (e) { stEstado("st.sin_conexion"); }
  }
  async function stMirar() {  // sin asistente (programa sin soporte) no se enseña el recuadro
    try {
      const r = await fetch("soporte", { credentials: "same-origin" });
      if (r.status === 404) { const c = $("g-soporte"); (c.closest(".g-caja") || c).hidden = true; }
    } catch (e) { /* sin red: ya se mirará */ }
  }
  $("st-abrir").onclick = () => {
    st.abierto = !st.abierto;
    $("st-chat").hidden = !st.abierto;
    $("st-abrir").setAttribute("aria-expanded", String(st.abierto));
    $("st-abrir-txt").textContent = tr(st.abierto ? "st.cerrar" : "st.abrir");
    clearInterval(st.reloj);
    if (st.abierto) {
      stCargar(); $("st-texto").focus();
      st.reloj = setInterval(() => { if (document.visibilityState === "visible") stCargar(); }, 15000);
    }
  };
  $("st-form").onsubmit = async (ev) => {
    ev.preventDefault();
    const texto = $("st-texto").value.trim();
    if (!texto) return;
    $("st-enviar").disabled = true;
    try {
      const r = await fetch("soporte/chat", { method: "POST", credentials: "same-origin",
        headers: { "Content-Type": "application/json" }, body: JSON.stringify({ texto }) });
      if (!r.ok) throw new Error(r.status);
      const d = await r.json();
      $("st-texto").value = ""; stPintar(d.mensajes || [], d.pensando); stEstado("");
    } catch (e) { stEstado("st.no_enviado"); } finally { $("st-enviar").disabled = false; }
  };
  $("st-texto").addEventListener("keydown", (ev) => {  // Intro envía; Mayús+Intro, otra línea
    if (ev.key === "Enter" && !ev.shiftKey && !ev.isComposing) { ev.preventDefault(); $("st-form").requestSubmit(); }
  });
  stMirar();

  // ---- «Dejarlo como estaba»: devuelve VS Code y el cerebro a la copia que hizo el instalador ----
  const rs = { seguro: null };
  function rsEstado(clave) { const e = $("rs-estado"); e.hidden = !clave; e.textContent = clave ? tr(clave) : ""; }
  async function rsMirar() {
    try {
      const r = await fetch("restablecer", { credentials: "same-origin" });
      if (!r.ok) return;
      const m = /^(\d{4})-(\d{2})-(\d{2})_(\d{2})(\d{2})/.exec((await r.json()).copia || "");
      $("rs").hidden = !m;
      if (m) $("rs-fecha").textContent = new Date(+m[1], m[2] - 1, +m[3], +m[4], +m[5])
        .toLocaleString(window.textos.locale(), { day: "numeric", month: "long", year: "numeric", hour: "2-digit", minute: "2-digit" });
    } catch (e) { /* sin red: se mira otra vez al volver */ }
  }
  $("rs-boton").onclick = async () => {
    const b = $("rs-boton");
    if (!rs.seguro) {  // primero pide pulsar otra vez, para no hacerlo sin querer
      b.textContent = tr("rs.seguro"); b.classList.add("peligro");
      rs.seguro = setTimeout(() => { rs.seguro = null; b.textContent = tr("rs.boton"); b.classList.remove("peligro"); }, 5000);
      return;
    }
    clearTimeout(rs.seguro); rs.seguro = null;
    b.disabled = true; b.classList.remove("peligro"); b.textContent = tr("rs.boton"); rsEstado("rs.haciendo");
    try {
      const r = await fetch("restablecer", { method: "POST", credentials: "same-origin",
        headers: { "Content-Type": "application/json" }, body: JSON.stringify({ confirmar: true }) });
      rsEstado(r.ok ? "rs.hecho" : "rs.fallo");
    } catch (e) { rsEstado("rs.fallo"); } finally { b.disabled = false; }
  };
  rsMirar();
  setInterval(() => { if (ve("gastos") && !document.hidden) pintarGastos(); }, 60000);
  function destino(ruta) {
    if (vista === "ia") return `${ruta}?destino=ia`;
    if (pc) return `${ruta}?destino=vscode&sobre=${encodeURIComponent(pc)}`;
    return vista === "vscode" ? `${ruta}?destino=vscode` : ruta;
  }
  // ----- pestaña IA: subidas, resultados (texto, fotos, PDF) y lo que lleva gastado cada IA hoy -----
  async function cargarIA() {
    try {
      const r = await fetch("ia/historial", { credentials: "same-origin" });
      if (r.ok) pintarIA(await r.json());
    } catch (e) { /* sin conexión: se queda lo que había */ }
  }
  setInterval(() => { if (ve("ia") && !document.hidden) cargarIA(); }, 30000);
  if (PC) setTimeout(() => { cargarIA(); pintarGastos(); actualizarMosaico(); }, 300);
  // ----- Visualizador (pestaña Nexo): lo que Claude o Nexo mandan para enseñar. Cerrado y pequeño hasta que llega algo
  // nuevo; entonces se abre solo con ello (web, proyecto, foto, PDF, vídeo) y con «Mandar al WhatsApp».
  let visorLista = [], visorActual = null, visorVisto = "";
  try { visorVisto = localStorage.getItem("nexo-visor-visto") || ""; } catch (e) { /* nada */ }
  function plegarVisor(abrir) {
    if (PC) abrir = true;  // en el PC va siempre abierto: el recuadro ya se quita con su X
    $("visor-cuerpo").hidden = !abrir;
    $("visor-plegar").setAttribute("aria-expanded", abrir ? "true" : "false");
    $("visualizador").classList.toggle("abierto", abrir);
  }
  function verVisor(x) {
    visorActual = x;
    const m = $("visor-marco"); m.replaceChildren();
    const ver = x.ver || x.url;
    if (x.tipo === "imagen") { const i = document.createElement("img"); i.src = ver; i.alt = x.titulo; m.appendChild(i); }
    else if (x.tipo === "video") { const v = document.createElement("video"); v.src = ver; v.controls = true; v.playsInline = true; m.appendChild(v); }
    else if (["html", "proyecto", "pdf"].includes(x.tipo)) {
      const f = document.createElement("iframe"); f.src = ver; f.title = x.titulo; f.loading = "lazy";
      if (x.tipo !== "pdf") f.setAttribute("sandbox", "allow-scripts allow-forms allow-popups allow-modals");
      m.appendChild(f);
    } else {  // una web de fuera (muchas no se dejan meter dentro) o un archivo: su ficha y el botón de abrir
      const d = document.createElement("div"); d.className = "visor-ficha";
      const b = document.createElement("b"); b.textContent = x.titulo;
      const s = document.createElement("span"); s.textContent = x.url || tr("visor.archivo");
      d.append(b, s); m.appendChild(d);
    }
    $("visor-abrir").href = ver;
    $("visor-abrir").textContent = x.tipo === "web" ? tr("visor.abrir_web") : tr("visor.abrir");
    $("visor-resumen").textContent = x.titulo;
    $("visor-lista").querySelectorAll("li").forEach((li) => li.classList.toggle("actual", li.dataset.id === x.id));
  }
  // WhatsApp de NexoControl: lo que se pide «por WhatsApp» llega desde el número de NexoControl
  async function cargarWa() {
    let d;
    try { const r = await fetch("whatsapp/estado", { credentials: "same-origin" }); if (!r.ok) return; d = await r.json(); } catch (e) { return; }
    $("wa-nexo").hidden = !d.disponible;
    $("wa-sin").hidden = !!d.unido; $("wa-con").hidden = !d.unido;
    if (d.unido) $("wa-nota").textContent = tr("wa.como");
  }
  async function postWa(que) {
    try {
      const r = await fetch(`whatsapp/${que}`, { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" }, body: "{}" });
      return await r.json();
    } catch (e) { return { error: tr("v.sin_conexion") }; }
  }
  $("wa-conectar").onclick = async () => {
    const d = await postWa("conectar");
    if (d.enlace) { $("wa-nota").textContent = tr("wa.esperando"); window.location.href = d.enlace; }
    else $("wa-nota").textContent = d.error || "";
  };
  $("wa-soltar").onclick = async () => { await postWa("soltar"); cargarWa(); };

  async function cargarVisor() {
    try {
      const r = await fetch("visor", { credentials: "same-origin" });
      if (!r.ok) return;
      visorLista = (await r.json()).lista || [];
    } catch (e) { return; }
    const ul = $("visor-lista"); ul.replaceChildren();
    for (const x of visorLista) {
      const li = document.createElement("li"); li.dataset.id = x.id;
      const b = document.createElement("button"); b.type = "button"; b.textContent = x.titulo;
      b.onclick = () => verVisor(x);
      li.appendChild(b); ul.appendChild(li);
    }
    const ultimo = visorLista[0];
    if (!ultimo) { visorActual = null; $("visor-marco").replaceChildren(); $("visor-resumen").textContent = tr("visor.vacio"); plegarVisor(false); return; }
    if (ultimo.id !== visorVisto) {  // ha llegado algo nuevo: se abre solo con ello
      visorVisto = ultimo.id;
      try { localStorage.setItem("nexo-visor-visto", visorVisto); } catch (e) { /* nada */ }
      verVisor(ultimo); plegarVisor(true);
    } else if (!visorActual || !visorLista.some((x) => x.id === visorActual.id)) verVisor(ultimo);
  }
  $("visor-plegar").onclick = () => plegarVisor($("visor-cuerpo").hidden);
  if (PC) plegarVisor(true);
  $("visor-wa").onclick = async () => {
    if (!visorActual) return;
    const b = $("visor-wa"); b.disabled = true; b.textContent = tr("ia.mandando");
    try {
      const x = await (await fetch("visor/whatsapp", { method: "POST", credentials: "same-origin",
        headers: { "Content-Type": "application/json" }, body: JSON.stringify({ id: visorActual.id }) })).json();
      b.textContent = x.ok ? tr("ia.mandado") : (x.error || tr("ia.no_mandado"));
    } catch (e) { b.textContent = tr("ia.no_mandado"); }
    setTimeout(() => { b.disabled = false; b.textContent = tr("ia.whatsapp"); }, 6000);
  };
  $("visor-quitar").onclick = async () => {
    if (!visorActual) return;
    try { await fetch("visor/quitar", { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ id: visorActual.id }) }); } catch (e) { /* nada */ }
    visorActual = null; cargarVisor();
  };
  setInterval(() => { if ((PC || vista === "vscode" || vista === "ia") && !document.hidden) cargarVisor(); }, 5000);  // Nexo e IA
  cargarVisor();
  function botonWhatsapp(nombre) {
    const b = document.createElement("button");
    b.type = "button"; b.className = "boton"; b.textContent = tr("ia.whatsapp");
    b.onclick = async () => {
      b.disabled = true; b.textContent = tr("ia.mandando");
      try {
        const x = await (await fetch("ia/whatsapp", { method: "POST", credentials: "same-origin",
          headers: { "Content-Type": "application/json" }, body: JSON.stringify({ nombre }) })).json();
        b.textContent = x.ok ? tr("ia.mandado") : tr("ia.no_mandado");
      } catch (e) { b.textContent = tr("ia.no_mandado"); }
      setTimeout(() => { b.disabled = false; b.textContent = tr("ia.whatsapp"); }, 6000);
    };
    return b;
  }
  function pintarSubidas(lista) {
    const ul = $("ia-subidas");
    ul.querySelectorAll("li.ia-subida").forEach((x) => x.remove());
    for (const a of lista || []) {
      const li = document.createElement("li"); li.className = "ia-subida";
      if (a.tipo === "imagen") { const img = document.createElement("img"); img.src = a.url; img.alt = a.titulo || tr("ia.foto"); li.appendChild(img); }
      else if (a.tipo === "audio") {
        const d = document.createElement("span"); d.className = "doc audio"; d.textContent = `🎙 ${tr("ia.tu_voz")}`;
        const au = document.createElement("audio"); au.src = a.url; au.controls = true; au.preload = "none";
        d.appendChild(au); li.appendChild(d);
      }
      else { const d = document.createElement("span"); d.className = "doc"; d.textContent = `📄 ${a.titulo || "PDF"}`; li.appendChild(d); }
      const x = document.createElement("button"); x.type = "button"; x.className = "quitar"; x.textContent = "✕";
      x.setAttribute("aria-label", tr("ia.quitar", { n: a.titulo || "" }));
      x.onclick = async () => {
        li.remove();
        try { await fetch("ia/quitar", { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ nombre: a.nombre }) }); } catch (e) { /* nada */ }
      };
      li.appendChild(x);
      ul.appendChild(li);
    }
  }
  async function subirIA(archivos) {
    let bien = true;
    for (const f of archivos) {
      $("ia-subir-nota").textContent = tr("ia.subiendo", { n: f.name });
      try {
        const r = await fetch("ia/subir", { method: "POST", credentials: "same-origin", body: f,
          headers: { "Content-Type": f.type || "application/octet-stream", "X-Nombre": encodeURIComponent(f.name) } });
        const d = await r.json();
        if (!d.ok) { $("ia-subir-nota").textContent = d.error || tr("ia.no_subido"); bien = false; continue; }
      } catch (e) { $("ia-subir-nota").textContent = tr("ia.no_subido_conexion"); bien = false; continue; }
    }
    if (bien) $("ia-subir-nota").textContent = tr("ia.subido");
    cargarIA();
  }
  $("ia-archivo").addEventListener("change", () => {
    const archivos = [...$("ia-archivo").files];
    $("ia-archivo").value = "";
    subirIA(archivos);
  });
  // Grabar tu voz (para tu avatar): hasta 60 s; se sube sola al parar.
  let grabadoraVoz = null, grabacionFin = 0, grabacionReloj = 0;
  function pararGrabacion() { if (grabadoraVoz && grabadoraVoz.state === "recording") grabadoraVoz.stop(); }
  $("ia-grabar").addEventListener("click", async () => {
    if (grabadoraVoz && grabadoraVoz.state === "recording") { pararGrabacion(); return; }
    let flujo;
    try { flujo = await navigator.mediaDevices.getUserMedia({ audio: true }); }
    catch (e) { $("ia-subir-nota").textContent = tr("ia.sin_micro"); return; }
    const trozos = [];
    grabadoraVoz = new MediaRecorder(flujo);
    grabadoraVoz.ondataavailable = (ev) => { if (ev.data.size) trozos.push(ev.data); };
    grabadoraVoz.onstop = () => {
      clearInterval(grabacionReloj);
      flujo.getTracks().forEach((t) => t.stop());
      $("ia-grabar").classList.remove("grabando");
      $("ia-grabar-t").textContent = tr("ia.grabar");
      const tipo = grabadoraVoz.mimeType || "audio/webm";
      const ext = tipo.includes("mp4") ? "m4a" : tipo.includes("ogg") ? "ogg" : "webm";
      if (trozos.length) subirIA([new File(trozos, `${tr("ia.tu_voz")}.${ext}`, { type: tipo })]);
    };
    grabadoraVoz.start();
    grabacionFin = Date.now() + 60000;
    $("ia-grabar").classList.add("grabando");
    const pintar = () => {
      const quedan = Math.max(0, Math.ceil((grabacionFin - Date.now()) / 1000));
      $("ia-grabar-t").textContent = tr("ia.parar", { s: quedan });
      if (!quedan) pararGrabacion();
    };
    pintar();
    grabacionReloj = setInterval(pintar, 500);
  });
  const UNIDAD_IA = { peticiones: "ia.u_peticiones", neuronas: "ia.u_neuronas" };
  function pintarIA(h) {
    const loc = window.textos.locale();
    const lista = $("ia-resultados");
    lista.replaceChildren();
    $("ia-vacio").hidden = h.resultados.length > 0;
    for (const r of h.resultados) {
      const li = document.createElement("li");
      const p = document.createElement("p"); p.className = "ia-pregunta"; p.textContent = r.pregunta;
      const t = document.createElement("p"); t.className = "ia-texto"; t.textContent = r.texto;
      li.appendChild(p);
      if ((r.subidas || []).length) {  // lo que subiste para esa petición, en pequeño
        const fila = document.createElement("div"); fila.className = "ia-mini-subidas";
        for (const a of r.subidas) {
          if (a.tipo === "imagen") { const img = document.createElement("img"); img.src = a.url; img.alt = a.titulo || tr("ia.foto"); img.loading = "lazy"; fila.appendChild(img); }
          else { const d = document.createElement("span"); d.textContent = a.tipo === "audio" ? `🎙 ${tr("ia.tu_voz")}` : `📄 ${a.titulo || "PDF"}`; fila.appendChild(d); }
        }
        li.appendChild(fila);
      }
      li.appendChild(t);
      for (const a of r.adjuntos || []) {
        const caja = document.createElement("div"); caja.className = "ia-adjunto";
        const enl = document.createElement("a"); enl.href = a.url; enl.target = "_blank"; enl.rel = "noopener";
        if (a.tipo === "imagen") {
          const img = document.createElement("img"); img.src = a.url; img.alt = a.titulo || tr("ia.foto"); img.loading = "lazy";
          enl.appendChild(img);
        } else if (a.tipo === "video") {
          const v = document.createElement("video"); v.src = a.url; v.controls = true; v.playsInline = true; v.preload = "metadata";
          caja.append(v);
          enl.className = "boton"; enl.textContent = tr("ia.abrir_video");
        } else { enl.className = "boton"; enl.textContent = `📄 ${a.titulo || tr("ia.documento")}`; }
        caja.append(enl, botonWhatsapp(a.nombre));
        li.appendChild(caja);
      }
      const pie = document.createElement("p"); pie.className = "ia-pie";
      pie.textContent = new Date(r.momento * 1000).toLocaleString(loc, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })
        + (r.ia ? ` · ${r.ia}` : "");
      li.appendChild(pie);
      lista.appendChild(li);
    }
    pintarSubidas(h.subidas);
    const u = $("ia-uso");
    u.replaceChildren();
    for (const d of h.uso || []) {
      const li = document.createElement("li");
      const n = document.createElement("b"); n.textContent = d.nombre;
      const m = document.createElement("meter"); m.min = 0; m.max = 100; m.low = 70; m.high = 90; m.optimum = 0; m.value = d.pct || 0;
      const x = document.createElement("span");
      if (d.tope) x.textContent = tr("ia.lleva", { usado: d.usado.toLocaleString(loc), tope: d.tope.toLocaleString(loc),
        unidad: UNIDAD_IA[d.unidad] ? tr(UNIDAD_IA[d.unidad]) : d.unidad, quedan: d.quedan.toLocaleString(loc) });
      else if (d.nuestras) x.textContent = tr("ia.sin_tope", { n: d.nuestras });
      else x.textContent = tr("ia.sin_usar");
      li.append(n, m, x);
      u.appendChild(li);
    }
    for (const [id, nombre] of [["m-groq", "Groq"], ["m-cerebras", "Cerebras"]]) {
      const d = (h.uso || []).find((z) => z.nombre === nombre);
      $(id).querySelector(".valor").textContent = d && d.pct != null ? Math.round(d.pct) : (d && d.nuestras === 0 ? "0" : "--");
    }
  }

  async function cargarOficina() {
    try {
      const r = await fetchOriginal("oficina", { credentials: "same-origin" });
      if (r.ok) { listaOficina = await r.json(); pintarOrdenadores(); }
    } catch (e) { /* sin ordenadores de oficina */ }
  }
  cargarOficina(); setInterval(() => { if (ve("ordenadores")) cargarOficina(); }, 15000);

  // ----- ficha de un ordenador de la oficina -----
  function grafico(hist) {
    const svg = $("pc-grafico"), W = 300, H = 120, ns = "http://www.w3.org/2000/svg";
    svg.replaceChildren();
    for (const y of [0, 50, 100]) {
      const l = document.createElementNS(ns, "line");
      l.setAttribute("class", "rejilla"); l.setAttribute("x1", 0); l.setAttribute("x2", W);
      l.setAttribute("y1", H - y * H / 100); l.setAttribute("y2", H - y * H / 100); svg.appendChild(l);
    }
    if (hist.length < 2) return;
    const t0 = hist[0].t, t1 = hist[hist.length - 1].t;
    for (const [k, cls] of [["cpu", "g-cpu"], ["ram", "g-ram"], ["temp", "g-temp"]]) {
      const pts = hist.filter((h) => h[k] != null)
        .map((h) => `${((h.t - t0) / ((t1 - t0) || 1) * W).toFixed(1)},${(H - Math.min(100, h[k]) * H / 100).toFixed(1)}`);
      if (pts.length < 2) continue;
      const pl = document.createElementNS(ns, "polyline");
      pl.setAttribute("class", cls); pl.setAttribute("points", pts.join(" "));
      svg.appendChild(pl);
    }
  }
  function tiempoEncendido(s) {
    const d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60);
    return d ? `${d} d ${h} h` : h ? `${h} h ${m} min` : `${m} min`;
  }
  function pintarPc(f) {
    const fr = $("pc-frase");
    fr.textContent = f.frase; fr.dataset.trabajando = !f.encendido ? "apagado" : f.trabajando ? "si" : "no";
    const av = $("pc-avisos"); av.replaceChildren();
    for (const a of f.avisos || []) {
      const li = document.createElement("li"); li.dataset.nivel = a.nivel; li.textContent = a.texto; av.appendChild(li);
    }
    const d = f.datos, ci = $("pc-cifras"); ci.replaceChildren();
    const cifra = (valor, texto, niv) => {
      const li = document.createElement("li"), b = document.createElement("b"), sp = document.createElement("span");
      b.textContent = valor; sp.textContent = texto; li.append(b, sp); if (niv) li.dataset.nivel = niv; ci.appendChild(li);
    };
    if (d) {
      cifra(d.temp != null ? `${Math.round(d.temp)} °C` : "--", tr(d.temp != null ? "m.pc_temp" : "m.pc_temp_sin"), nivel(d.temp, [75, 85]));
      cifra(`${Math.round(d.cpu)} %`, tr("m.pc_cpu", { n: d.nucleos || "?" }), nivel(d.cpu, [80, 95]));
      cifra(`${Math.round(d.ram_pct)} %`, tr("m.pc_ram", { gb: d.ram_total_gb }), nivel(d.ram_pct, [80, 90]));
      cifra(`${Math.round(d.disco_libre_gb)} GB`, tr("m.pc_disco", { p: Math.round(100 - d.disco_pct) }), d.disco_libre_gb < 10 ? "aviso" : "");
      cifra(tiempoEncendido(d.uptime_s), tr("m.pc_encendido"));
      const c = d.cola;
      if (c) cifra(`${c.en_curso.length} / ${c.pendiente}`, tr("m.pc_tareas", { n: c.hechas_hoy }));
      anillo("a-temp", d.temp || 0, nivel(d.temp, [75, 85]));
      anillo("a-ram", d.ram_pct, nivel(d.ram_pct, [80, 90]));
      anillo("a-cpu", d.cpu, "");
    } else {
      cifra("--", tr("m.pc_sin_datos"));
      anillo("a-temp", 0, ""); anillo("a-ram", 0, ""); anillo("a-cpu", 0, "");
    }
    grafico(f.historial || []);
    const pr = $("pc-procesos"); pr.replaceChildren();
    for (const x of (d && d.procesos) || []) fila(pr, x.orden, `${x.cpu.toFixed(1)} %`);
    if (!d || !(d.procesos || []).length) fila(pr, d ? tr("m.pc_nada") : tr("m.pc_sin_datos"), "");
    const se = $("pc-servicios"); se.replaceChildren();
    for (const [n, e] of Object.entries((d && d.servicios) || {})) {
      fila(se, n, e === "active" ? tr("m.pc_funcionando") : tr("m.pc_parado", { e }), e === "active" ? "ok" : "grave");
    }
  }
  function pedirPc(que) {
    desbloquear();
    if (ocupado || !pc) return;
    const t = tr(que === "informe" ? "m.pc_pide_informe" : "m.pc_pide_revision");
    mandar(destino("texto"), JSON.stringify({ texto: t }), "application/json");
  }
  $("pc-revision").onclick = () => pedirPc("revision");
  $("pc-informe").onclick = () => pedirPc("informe");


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
    $("cuenta-ficha").hidden = !c.correo;
    if (c.correo) {
      $("cuenta-letra").textContent = c.correo[0].toUpperCase(); $("cuenta-correo").textContent = c.correo;
      $("cuenta-org").textContent = c.organizacion || ""; $("cuenta-plan").textContent = c.plan || "--";
      $("cuenta-plan").hidden = !c.plan;
      fila(ul, tr("cuenta.acceso"), c.metodo || "--");
    } else for (const [k, x] of [[tr("cuenta.acceso"), c.metodo], [tr("cuenta.correo"), c.correo], [tr("cuenta.org"), c.organizacion], [tr("cuenta.plan"), c.plan]]) fila(ul, k, x || "--");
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
    const lis = e.avisos || [], cuantos = (n) => lis.filter((a) => (a.nivel || "ok") === n).length;
    rosca($("rev-resumen"), tr("rev.puntos"), [
      { n: cuantos("ok"), clase: "r-bien", txt: tr("rev.bien") }, { n: cuantos("aviso"), clase: "r-aviso", txt: tr("rev.avisos") },
      { n: cuantos("grave"), clase: "r-grave", txt: tr("rev.graves") }]);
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
    if (pc) {
      try {
        const r = await fetchOriginal(`oficina/${encodeURIComponent(pc)}`, { credentials: "same-origin" });
        if (r.ok) pintarPc(await r.json());
        else if (r.status === 404) ponerVista("ordenadores");
      } catch (e) { /* se reintenta */ }
      return;
    }
    try {
      const r = await fetch(aLaVista() ? "estado?visible=1" : "estado", { credentials: "same-origin" });
      if (equipo) { if (r.ok) apagados.delete(equipo); else apagados.add(equipo); }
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

  // Una sola consulta a la vez: el PC tarda varios segundos en preparar la voz de cada mensaje y, si salía otra
  // consulta mientras tanto con la misma «desde», el mensaje llegaba dos veces y se leía dos veces.
  let mirando = false;
  const leidos = new Set();
  function yaLeido(x) {
    const k = `${x.momento}|${x.texto}`;
    if (leidos.has(k)) return true;
    leidos.add(k); if (leidos.size > 200) leidos.delete(leidos.values().next().value);
    return false;
  }
  async function mirarAvisos() {
    if (mirando) return;
    mirando = true;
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
      if (aLaVista()) {  // con Nexo abierto (en el móvil a la vista; en el PC basta con estar abierto), VS Code habla por aquí
        for (const a of d.vscode || []) {
          if (a.movil === false || yaLeido(a)) continue;  // llegó con el móvil cerrado: ya lo leyó el ordenador
          if (navigator.vibrate) navigator.vibrate(120);
          decir({ texto: a.texto.replace(/[*`#|>_]+/g, " ").replace(/\s+/g, " ").trim(), audio: a.audio || null });
        }
      }
    } catch (e) { /* se reintenta */ } finally { mirando = false; }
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
    if (sonando) return;  // ya suena algo: el móvil ya deja sonar audio
    reproductor.onended = reproductor.onerror = null;  // que el sonido mudo no cambie la pantalla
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

  // La respuesta se oye (voz que manda Nexo); si no hay audio, la voz del propio móvil.
  // Todo lo que hay que decir va a una cola y suena en orden, sin cortar lo anterior: VS Code manda varios
  // mensajes seguidos mientras trabaja y hay que oírlos todos.
  const cola = [];
  let sonando = false, actual = null, turno = 0;  // turno: al callar o grabar, los avisos viejos de «terminado» no cuentan
  function decir(r) {
    ultimo = r;
    $("b-repetir").disabled = false;
    cola.push(r);
    if (!sonando) siguiente();
  }

  function siguiente() {
    const r = cola.shift();
    if (!r) { sonando = false; actual = null; turno++; return estado("reposo", tr("m.linea")); }
    sonando = true;
    actual = r;
    const mio = ++turno;
    const luego = () => { if (mio === turno) siguiente(); };
    $("dicho").textContent = r.texto;
    estado("hablando", tr("m.responde"));
    if (r.audio) {
      reproductor.pause();
      reproductor.src = conEquipo(r.audio);
      reproductor.onended = luego;
      reproductor.onerror = () => { if (mio === turno) hablar(r.texto, luego); };  // audio caducado: voz del móvil
      reproductor.play().catch(() => { if (mio !== turno) return; cola.unshift(r); sonando = false; turno++; pedirToque(); });
      return;
    }
    hablar(r.texto, luego);
  }

  function hablar(texto, alAcabar) {
    const fin = alAcabar || (() => estado("reposo", tr("m.linea")));
    if (!("speechSynthesis" in window)) return fin();
    const f = new SpeechSynthesisUtterance(texto);
    const voces = speechSynthesis.getVoices();
    const loc = window.textos.locale();
    f.voice = voces.find((v) => v.lang === loc) || voces.find((v) => v.lang.startsWith(window.textos.idioma())) || null;
    f.lang = f.voice ? f.voice.lang : loc;
    f.onend = f.onerror = fin;
    estado("hablando", tr("m.responde"));
    speechSynthesis.speak(f);
  }

  function mostrar(d) {
    decir({ texto: d.respuesta, audio: d.audio || null });
    if (ve("ia")) cargarIA();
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
    if (sonando && actual) cola.unshift(actual);  // lo que se cortó se vuelve a decir después
    sonando = false;
    turno++;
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
    cola.length = 0;
    sonando = false;
    turno++;
    reproductor.pause();
    if ("speechSynthesis" in window) speechSynthesis.cancel();
    if (!grabadora && !ocupado) estado("reposo", tr("m.linea"));
  }
  $("b-repetir").onclick = () => { desbloquear(); if (ultimo.texto) decir(ultimo); };
  $("b-oir").onclick = () => {
    $("b-oir").hidden = true;
    if (!cola.length && ultimo.texto) cola.push(ultimo);
    if (!sonando) siguiente();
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
  // «estoy abierto»: desde cualquier pestaña (también la ficha de un ordenador), siempre a este Nexo
  function avisarPresente() { if (aLaVista() && !equipo) fetchOriginal("presente", { credentials: "same-origin" }).catch(() => {}); }
  avisarPresente(); setInterval(avisarPresente, 3000);
  refrescar(); setInterval(refrescar, 3000);
  setInterval(mirarAvisos, 5000);
  setTimeout(mirarAvisos, 1200);  // al volver a la aplicación, recoger enseguida lo que se contestó mientras tanto
  document.addEventListener("visibilitychange", () => { if (!document.hidden) { avisarPresente(); mirarAvisos(); refrescar(); if (vista === "ia") cargarWa(); } });
})();
