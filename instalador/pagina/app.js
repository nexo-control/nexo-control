"use strict";
// Instalador de NexoControl: cada paso es una pantalla con su foto, su texto y su voz (pagina/textos.json, pagina/voz/).
(() => {
  const $ = (id) => document.getElementById(id);
  const api = () => (window.pywebview && window.pywebview.api) || null;  // el lado Python (lanzador.py)
  const PASOS = ["bienvenida", "analisis", "programas", "claude", "control", "cerebro", "datos", "altas", "herramientas", "listo"];
  let T = null, idioma = "es", pantalla = "bienvenida", vozActiva = localStorage.getItem("nexo-instalador-voz") !== "no";

  const el = (tag, attrs = {}, ...hijos) => {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (v == null) continue;
      if (k === "class") e.className = v; else if (k === "text") e.textContent = v; else if (k.startsWith("on")) e[k] = v; else e.setAttribute(k, v);
    }
    for (const h of hijos) if (h != null) e.append(h);
    return e;
  };

  // ---- fotos: cambian con un fundido al cambiar de paso ----
  const VERSION_FOTOS = 4;
  let fotoActual = "bienvenida";
  function foto(nombre) {
    if (nombre === fotoActual) return;
    fotoActual = nombre;
    const a = $("foto-a"), b = $("foto-b"), visible = a.classList.contains("activa") ? a : b, oculta = visible === a ? b : a;
    oculta.onload = () => { oculta.classList.add("activa"); visible.classList.remove("activa"); };
    oculta.src = `img/${nombre}.jpg?v=${VERSION_FOTOS}`;  // si se cambia una foto, se sube el número
  }

  // ---- voz ----
  const VELOCIDAD_VOZ = 1.15;
  let enCola = null;  // lo siguiente que hay que decir cuando acabe lo que suena (sin cortar a media frase)
  const PAUSA_DIAPO = 600;   // paso 10: tras acabar la frase de una diapositiva, la siguiente sale sola
  $("voz").addEventListener("ended", () => {
    if (enCola) { const n = enCola; enCola = null; hablar(n); return; }
    if (typeof pasarDiapo === "function") pasarDiapo();
  });
  function hablarDespues(nombre) {
    const v = $("voz");
    if (v.paused || v.ended) hablar(nombre); else enCola = nombre;
  }
  function hablar(nombre) {
    const v = $("voz");
    enCola = null;
    v.pause();
    if (!vozActiva || !T[idioma][nombre] || !T[idioma][nombre].voz) return;
    v.src = `voz/${idioma}/${nombre}.mp3`;
    v.defaultPlaybackRate = v.playbackRate = VELOCIDAD_VOZ;  // un poco más ágil, con el mismo tono
    v.play().catch(() => { /* sin sonido: el texto ya está en pantalla */ });
  }
  function pintarVoz() {
    const b = $("b-voz");
    b.setAttribute("aria-pressed", String(vozActiva));
    b.title = T[idioma][vozActiva ? "voz_on" : "voz_off"]; b.setAttribute("aria-label", b.title);
  }
  $("b-voz").onclick = () => {
    vozActiva = !vozActiva; localStorage.setItem("nexo-instalador-voz", vozActiva ? "si" : "no");
    pintarVoz();
    if (vozActiva) hablar(VOZ[pantalla] ? VOZ[pantalla]() : pantalla); else $("voz").pause();
  };

  // ---- barra de pasos ----
  function pintarPasos(actual) {
    const i = PASOS.indexOf(actual);
    $("pasos").replaceChildren(...T[idioma].pasos.map((nombre, n) =>
      el("li", { class: n < i ? "hecho" : n === i ? "actual" : "", title: nombre, "aria-label": nombre, "aria-current": n === i ? "step" : "false" })));
    $("paso-nombre").replaceChildren(T[idioma].paso.replace("{n}", i + 1).replace("{total}", PASOS.length) + " · ",
      el("b", { text: T[idioma].pasos[i] }));
  }

  // ---- pantallas ----
  const PANTALLAS = {
    bienvenida(t) {
      return [el("img", { class: "logo-grande", src: "nexo-512.png", alt: "" }), el("h1", { text: t.titulo }), el("p", { class: "texto", text: t.texto }),
        el("div", { class: "acciones" }, el("button", { class: "boton principal", type: "button", text: t.boton, onclick: () => ir("permiso") })),
        el("p", { class: "detalle", text: t.detalle })];
    },
    permiso(t) {
      return [el("h1", { text: t.titulo }), el("p", { class: "texto", text: t.texto }),
        el("ul", { class: "lista" }, ...t.lista.map((x) => el("li", { text: x }))),
        privacidad(t),
        el("div", { class: "acciones" },
          el("button", { class: "boton principal", type: "button", text: t.boton, onclick: () => ir("analisis") }),
          el("button", { class: "boton", type: "button", text: t.no, onclick: () => ir("bienvenida") })),
        el("p", { class: "nota", id: "nota" })];
    },
    analisis(t) {
      if (!analizando && !orden.length) analizar();
      return [el("h1", { class: "compacto", text: t.titulo }), el("p", { class: "texto", text: t.texto }), rejilla(false)];
    },
    informe(t) {
      const faltan = (resumen.instalar || []).map((id) => t.items[id].nombre);
      const texto = faltan.length ? t.texto_falta.replace("{lista}", faltan.join(", ")) : t.texto_todo;
      return [el("h1", { class: "compacto", text: t.titulo }), el("p", { class: "texto", text: texto }), rejilla(true),
        el("div", { class: "acciones" }, el("button", { class: "boton principal", type: "button", text: t.boton, onclick: () => ir("programas") })),
        el("p", { class: "nota", id: "nota" })];
    },
  };
  PANTALLAS.programas = (t) => {
    if (!prep) preparar();
    const listo = prep && prep.terminado, conPagina = listo && Object.values(prep.estados).includes("pagina");
    return [el("h1", { class: "compacto", text: t.titulo }),
      el("p", { class: "texto", id: "prep-texto", text: !listo ? t.texto : prep.copia === "fallo" ? t.texto_sin_copia : conPagina ? t.texto_pagina : t.texto_listo }),
      el("ul", { class: "pasos-lista", id: "prep-lista" }, ...filasPrep(t)),
      el("div", { class: "acciones", id: "prep-acciones", hidden: listo ? null : "" },
        el("button", { class: "boton principal", type: "button", text: t.boton, onclick: () => ir("claude") })),
      el("p", { class: "nota", id: "nota" })];
  };
  const FOTO = { bienvenida: "bienvenida", permiso: "analisis", analisis: "analisis", informe: "explica3", programas: "programas", claude: "claude", control: "control" };
  const PASO = { bienvenida: "bienvenida", permiso: "analisis", analisis: "analisis", informe: "analisis", programas: "programas", claude: "claude", control: "control" };
  const VOZ = { informe: () => ((resumen.instalar || []).length ? "informe" : "informe_todo"),
    programas: () => (!(prep && prep.terminado) ? "programas" : prep.copia === "fallo" ? "programas_sin_copia" : "programas_listo"),
    claude: () => (!cl ? "claude" : cl.listo ? "claude_listo" : fase(cl) === "gratis" ? "claude_gratis" : "claude"),
    control: () => (!(ctl && ctl.terminado) ? "control" : ctl.error ? "control_fallo" : "control_listo") };

  // ---- paso 4: Claude (lo hace cuenta.py: extensión, y abrir la página de Claude si no hay sesión) ----
  let cl = null, clVoz = null;
  PANTALLAS.claude = (t) => {
    if (!cl) vigilarClaude();
    const e = cl || { extension: "pendiente", sesion: false, entrando: false, listo: false };
    const gratis = e.sesion && !e.de_pago;
    const texto = e.listo ? t.texto_listo : gratis ? t.texto_gratis : e.entrando ? t.texto_entrando : t.texto;
    const botones = e.listo ? [el("button", { class: "boton principal", type: "button", text: t.boton, onclick: () => ir("control") })]
      : gratis ? [el("button", { class: "boton principal", type: "button", text: t.mejorar, onclick: () => api() && api().claude_mejorar() })]
      : e.entrando ? [el("button", { class: "boton", type: "button", text: t.abrir_otra, onclick: () => api() && api().claude_entrar() })] : [];
    return [el("h1", { class: "compacto", text: t.titulo }), el("p", { class: "texto", text: texto }),
      el("ul", { class: "pasos-lista", id: "cl-lista" }, ...filasClaude(t, e)),
      el("div", { class: "acciones", hidden: botones.length ? null : "" }, ...botones),
      el("p", { class: "nota", id: "nota" })];
  };
  function filasClaude(t, e) {
    const cuenta = !e.sesion ? (e.entrando ? "esperando" : "comprobando") : e.de_pago ? "lista" : "gratis";
    const claseCuenta = { comprobando: "pendiente", esperando: "pendiente", gratis: "falta", lista: "hecho" }[cuenta];
    return [filaPrep("extension", t.extension.nombre, e.extension, t.extension[e.extension], t.extension.para),
      filaPrep("cuenta", t.cuenta.nombre, claseCuenta === "hecho" ? "hecho" : claseCuenta === "falta" ? "pagina" : "instalando",
        formato(t.cuenta[cuenta], { plan: (e.plan || "").replace(/^./, (c) => c.toUpperCase()) }), t.cuenta.para)];
  }
  const fase = (e) => (e.listo ? "listo" : e.sesion && !e.de_pago ? "gratis" : e.entrando ? "entrando" : "inicio");
  async function vigilarClaude() {
    const a = api();
    if (!a) return;
    cl = await a.claude_empezar();
    if (pantalla === "claude") ir("claude", true);  // pinta ya lo que hay (puede estar listo desde el principio)
    let antes = fase(cl);
    while (true) {
      await espera(2500);
      try { cl = await a.claude_estado(); } catch (e) { continue; }
      const ahora = fase(cl);
      if (pantalla === "claude") {
        if (ahora !== antes) {  // cambia el texto, los botones y lo que dice la voz
          ir("claude", true);
          if (ahora === "gratis") hablarDespues("claude_gratis");
          if (ahora === "listo") hablarDespues("claude_listo");
        } else { const l = $("cl-lista"); if (l) l.replaceChildren(...filasClaude(T[idioma].claude, cl)); }
      }
      antes = ahora;
      if (cl.listo) break;
    }
  }

  // ---- paso 5: el programa NexoControl (lo hace control.py con instalar.ps1, escondido) ----
  let ctl = null, ctlVigilando = false;
  const FASES_CTL = ["copiar", "paquetes", "voz", "accesos", "arranque"];
  PANTALLAS.control = (t) => {
    if (!ctl) vigilarControl();
    const e = ctl || { fases: {}, error: "", terminado: false };
    const bien = e.terminado && !e.error, mal = e.terminado && e.error;
    const botones = bien ? [el("button", { class: "boton principal", type: "button", text: t.boton, onclick: () => ir("cerebro") })]
      : mal ? [el("button", { class: "boton principal", type: "button", text: t.reintentar, onclick: () => vigilarControl() })] : [];
    return [el("h1", { class: "compacto", text: t.titulo }),
      el("p", { class: "texto", text: bien ? t.texto_listo : mal ? formato(t.texto_fallo, { error: e.error }) : t.texto }),
      el("ul", { class: "pasos-lista", id: "ctl-lista" }, ...filasControl(t, e)),
      el("div", { class: "acciones", hidden: botones.length ? null : "" }, ...botones),
      el("p", { class: "nota", id: "nota" })];
  };
  function filasControl(t, e) {
    const CL = { pendiente: "pendiente", instalando: "instalando", hecho: "hecho", fallo: "fallo" };
    return FASES_CTL.map((f) => {
      const est = (e.fases || {})[f] || "pendiente";
      return filaPrep(f, t.fases[f].nombre, CL[est], t.estados[est], t.fases[f].para);
    });
  }
  async function vigilarControl() {
    const a = api();
    if (!a || ctlVigilando) return;
    ctlVigilando = true;
    ctl = await a.control_empezar(idioma, datosAnonimos);
    if (pantalla === "control") ir("control", true);
    let antes = null;
    while (true) {
      await espera(1200);
      try { ctl = await a.control_estado(); } catch (e) { continue; }
      const actual = FASES_CTL.find((f) => ctl.fases[f] === "instalando") || null;
      if (actual && actual !== antes && T[idioma][`voz_${actual}`]) hablarDespues(`voz_${actual}`);  // explica cada parte
      antes = actual;
      if (pantalla === "control") { const l = $("ctl-lista"); if (l) l.replaceChildren(...filasControl(T[idioma].control, ctl)); }
      if (ctl.terminado) break;
    }
    ctlVigilando = false;
    if (pantalla === "control") { ir("control", true); hablarDespues(ctl.error ? "control_fallo" : "control_listo"); }
  }

  // ---- paso 6: el cerebro de Claude (lo hace habilidades.py; nunca toca lo que el cliente ya tenía) ----
  let cbFallo = false, cb = null, cbElegidas = null, cbNormas = true, cbEstado = null, cbVigilando = false;
  const DEPENDEN = ["humanizer", "cerebro-proyecto"];  // las normas las usan
  const bonito = (id) => id.replace(/-sms$/, "").replace(/-/g, " ").replace(/^./, (c) => c.toUpperCase());
  VOZ.cerebro = () => (!cb ? "-" : cbEstado ? (cbEstado.terminado ? "cerebro_listo" : "cerebro_instalando") : cb.plan.tiene ? "cerebro_tiene" : "cerebro");
  PANTALLAS.cerebro = (t) => {
    if (!cb && cbFallo) return [el("h1", { class: "compacto", text: t.titulo }), el("p", { class: "texto", text: t.texto_error }),
      el("div", { class: "acciones" },
        el("button", { class: "boton principal", type: "button", text: t.reintentar, onclick: () => { cbFallo = false; ir("cerebro", true); } }),
        el("button", { class: "boton", type: "button", text: t.saltar, onclick: () => ir("datos") }))];
    if (!cb) { cargarCerebro(); return [el("h1", { class: "compacto", text: t.titulo }), el("p", { class: "texto", text: t.preparando })]; }
    if (cb.idioma !== idioma && !cbEstado) cargarCerebro();  // nombres de los grupos y «para qué sirve» en el idioma nuevo
    return cbEstado ? pantallaInstalando(t) : pantallaElegir(t);
  };
  async function cargarCerebro() {
    const a = api();
    if (!a) return;
    const pedido = idioma, inicio = Date.now();
    try { cb = await a.cerebro_plan(pedido); } catch (e) {  // sin esto la pantalla se quedaba en blanco para siempre
      if (!cb) { cbFallo = true; if (pantalla === "cerebro") ir("cerebro", true); }
      return;
    }
    cb.idioma = pedido;
    const primera = !cbElegidas;
    if (primera) await espera(Math.max(0, 1200 - (Date.now() - inicio)));  // que se vea que primero revisa lo que tiene
    if (!cbElegidas) cbElegidas = new Set(cb.plan.nuevas);
    if (primera) cbNormas = cb.plan.normas !== "ya";
    if (pantalla === "cerebro") { if (primera) { ir("cerebro", true); hablar(VOZ.cerebro()); } else repintarElegir(); }
  }
  function pantallaElegir(t) {
    const p = cb.plan, ya = new Set(p.ya_tiene);
    const grupos = Object.keys(cb.grupos).map((g) => {
      const suyas = cb.habilidades.filter((h) => h.grupo === g);
      if (!suyas.length) return null;
      const libres = suyas.filter((h) => !ya.has(h.id)), marcadas = libres.filter((h) => cbElegidas.has(h.id)).length;
      const todo = el("input", { type: "checkbox", disabled: libres.length ? null : "" });
      todo.checked = libres.length > 0 && marcadas === libres.length;
      todo.indeterminate = marcadas > 0 && marcadas < libres.length;
      todo.onchange = () => { for (const h of libres) todo.checked ? cbElegidas.add(h.id) : cbElegidas.delete(h.id); repintarElegir(); };
      return el("section", { class: "cb-grupo" }, el("h2", {}, el("label", {}, todo, el("span", { text: `${cb.grupos[g]} · ${suyas.length}` }))),
        el("ul", {}, ...suyas.map((h) => casilla(h.id, bonito(h.id), h.para, ya.has(h.id) ? t.ya_la_tienes : null, ya.has(h.id) || cbElegidas.has(h.id),
          (v) => { v ? cbElegidas.add(h.id) : cbElegidas.delete(h.id); repintarElegir(); }))));
    });
    const normas = casilla("normas", t.normas.nombre, p.normas === "anadir" ? t.normas.para_anadir : t.normas.para, p.normas === "ya" ? t.normas_ya : null, p.normas === "ya" || cbNormas,
      (v) => { cbNormas = v; repintarElegir(); });
    const total = cbElegidas.size + (cbNormas && p.normas !== "ya" ? 1 : 0);
    return [el("h1", { class: "compacto", text: t.titulo }),
      el("p", { class: "texto", text: p.tiene ? t.texto_tiene : formato(t.texto_nuevo, { n: cb.habilidades.length }) }),
      p.tiene ? resumenCerebro(t.revisado, p, total) : null,
      p.tiene && cb.copia ? el("p", { class: "cb-copia", text: t.copia }) : null,
      el("div", { class: "cb-lista", id: "cb-lista" }, el("ul", { class: "cb-arriba" }, normas,
        p.suyas.length && !p.tiene ? el("li", { class: "cb-suyas", text: formato(t.suyas, { n: p.suyas.length }) }) : null), ...grupos),
      el("p", { class: "nota cb-aviso", id: "nota", text: avisoCerebro(t) }),
      el("div", { class: "acciones" }, el("button", { class: "boton principal", type: "button",  // si no le falta nada, sigue
        text: total ? formato(t.boton, { n: total }) : t.seguir, onclick: total ? instalarCerebro : () => ir("datos") }))];
  }
  function resumenCerebro(R, p, total) {  // lo que ha visto al revisar su cerebro y lo que se le añade
    const r = p.revisado || {}, chip = (texto, clase) => el("li", { class: clase, text: texto });
    return el("ul", { class: "cb-resumen", id: "cb-resumen", "aria-label": R.titulo },
      r.habilidades ? chip(formato(R.habilidades, { n: r.habilidades }), "tiene") : null,
      r.de_complementos ? chip(formato(R.complementos, { n: r.de_complementos }), "tiene") : null,
      r.normas ? chip(R.normas, "tiene") : null,
      p.ya_tiene.length ? chip(formato(R.ya, { n: p.ya_tiene.length }), "tiene") : null,
      chip(total ? formato(R.anado, { n: total }) : R.nada, total ? "anade" : "tiene"));
  }
  let datosAnonimos = true;  // datos anónimos al servidor de NexoControl (se pueden apagar aquí o luego en Servicios)
  function privacidad(t) {
    const c = el("input", { type: "checkbox", id: "cb-anonimos" });
    c.checked = datosAnonimos; c.onchange = () => { datosAnonimos = c.checked; };
    const enlace = el("button", { class: "enlace", type: "button", text: t.privacidad_enlace,
      onclick: () => { try { if (a) a.abrir_privacidad(idioma); } catch (e) { /* nada */ } } });
    return el("div", { class: "privacidad" }, el("p", { text: t.privacidad }),
      el("label", { for: "cb-anonimos" }, c, el("span", { text: t.privacidad_casilla })), enlace);
  }
  function casilla(id, nombre, para, chapa, marcada, cambiar) {
    const c = el("input", { type: "checkbox", id: `cb-${id}`, disabled: chapa ? "" : null });
    c.checked = marcada; c.onchange = () => cambiar(c.checked);
    return el("li", { class: "cb-fila" + (chapa ? " suya" : "") }, el("label", { for: `cb-${id}` }, c,
      el("span", { class: "cosa" }, el("b", { text: nombre }), el("small", { text: para })), chapa ? el("span", { class: "chapa", text: chapa }) : null));
  }
  function avisoCerebro(t) {
    if (cb.plan.normas === "ya") return "";
    if (!cbNormas) return t.aviso_normas;
    const ya = new Set(cb.plan.ya_tiene), ids = new Set(cb.habilidades.map((h) => h.id));
    const faltan = DEPENDEN.filter((d) => ids.has(d) && !ya.has(d) && !cbElegidas.has(d));
    return faltan.length ? formato(t.aviso_dependen, { lista: faltan.join(", ") }) : "";
  }
  function repintarElegir() {  // sin perder por dónde iba la lista
    const l = $("cb-lista"), arriba = l ? l.scrollTop : 0;
    const m = $("pantalla");
    m.replaceChildren(el("div", {}, ...PANTALLAS.cerebro(T[idioma].cerebro)));
    const n = $("cb-lista"); if (n) n.scrollTop = arriba;
  }
  function pantallaInstalando(t) {
    const e = cbEstado, est = e.estados || {}, hechos = Object.values(est).filter((x) => x === "hecho").length,
      fallos = Object.values(est).filter((x) => x === "fallo").length;
    const texto = !e.terminado ? t.texto_instalando : fallos ? formato(fallos === 1 ? t.texto_fallos_uno : t.texto_fallos, { n: fallos }) : formato(t.texto_listo, { n: hechos });
    return [el("h1", { class: "compacto", text: e.terminado ? t.titulo : t.titulo_instalando }), el("p", { class: "texto", id: "cb-texto", text: texto }),
      el("ul", { class: "pasos-lista cb-lista", id: "cb-lista" }, ...filasCerebro(t)),
      el("div", { class: "acciones", hidden: e.terminado ? null : "" },
        el("button", { class: "boton principal", type: "button", text: t.seguir, onclick: () => ir("datos") })),
      el("p", { class: "nota", id: "nota" })];
  }
  function filasCerebro(t) {
    const para = Object.fromEntries(cb.habilidades.map((h) => [h.id, h.para])), est = cbEstado.estados || {};
    const ids = Object.keys(est);
    if (cbEstado.terminado) ids.sort((a, b) => (est[b] === "fallo") - (est[a] === "fallo"));  // lo que no se pudo, arriba
    return ids.map((id) => id === "normas"
      ? filaPrep("cb-normas", t.normas.nombre, est[id], t.estados[est[id]], t.normas.para)
      : filaPrep(`cb-${id}`, bonito(id), est[id], t.estados[est[id]], para[id]));
  }
  async function instalarCerebro() {
    const a = api();
    if (!a || cbVigilando) return;
    cbVigilando = true;
    cbEstado = await a.cerebro_instalar([...cbElegidas], cbNormas && cb.plan.normas !== "ya");
    ir("cerebro");
    let antes = "";
    while (!cbEstado.terminado) {
      await espera(400);
      try { cbEstado = await a.cerebro_estado(); } catch (e) { continue; }
      if (pantalla !== "cerebro") continue;
      const l = $("cb-lista");
      if (!l) continue;
      for (const f of filasCerebro(T[idioma].cerebro)) {  // solo las que cambian, para que no parpadeen todas
        const vieja = $(f.id);
        if (!vieja) l.append(f); else if (vieja.className !== f.className) vieja.replaceWith(f);
      }
      const actual = Object.keys(cbEstado.estados).find((k) => cbEstado.estados[k] === "instalando") || "";
      if (actual && actual !== antes) { const f = $(`p-cb-${actual}`); if (f) f.scrollIntoView({ block: "nearest" }); }  // que se vea la que va
      antes = actual;
    }
    cbVigilando = false;
    if (pantalla === "cerebro") { ir("cerebro", true); hablarDespues("cerebro_listo"); }
  }

  // ---- paso 7: datos del cliente (los guarda perfil.py, cifrados; nunca una tarjeta) ----
  const CAMPOS = [["nombre", "given-name"], ["apellidos", "family-name"], ["correo", "email"], ["telefono", "tel"],
    ["nacimiento", "bday"], ["documento", "off"], ["direccion", "street-address"], ["ciudad", "address-level2"],
    ["codigo_postal", "postal-code"], ["provincia", "address-level1"], ["pais", "country-name"], ["empresa", "organization"]];
  let datos = null;
  PANTALLAS.datos = (t) => {
    if (!datos) { datos = {}; const a = api(); if (a) a.datos_leer().then((d) => { datos = d || {}; if (pantalla === "datos") ir("datos", true); }).catch(() => {}); }
    const campos = CAMPOS.map(([id, auto]) => el("label", { class: "campo" }, el("span", { text: t.campos[id] }),
      el("input", { id: `d-${id}`, type: id === "correo" ? "email" : id === "telefono" ? "tel" : "text", autocomplete: auto, maxlength: "200",
        value: datos[id] || null, spellcheck: "false" })));
    return [el("h1", { class: "compacto", text: t.titulo }), el("p", { class: "texto", text: t.texto }),
      el("p", { class: "cb-copia", text: t.seguro }),
      el("form", { class: "formulario", id: "d-form", onsubmit: (ev) => { ev.preventDefault(); guardarDatos(); } }, ...campos),
      el("div", { class: "acciones" },
        el("button", { class: "boton principal", type: "button", text: t.boton, onclick: guardarDatos }),
        el("button", { class: "boton", type: "button", text: t.saltar, onclick: () => ir("altas") })),
      el("p", { class: "nota", id: "nota" })];
  };
  async function guardarDatos() {
    const d = {};
    for (const [id] of CAMPOS) { const e = $(`d-${id}`); if (e) d[id] = e.value.trim(); }
    datos = d;
    const a = api();
    try { if (a) await a.datos_guardar(d); } catch (e) { /* sigue igual: se pueden poner luego */ }
    ir("altas");
  }

  // ---- paso 8: altas en las IA gratis (las apunta altas.py; Nexo las hace solo al terminar) ----
  let al = null, alElegidas = null, alHecho = null, alProveedor = null;
  PANTALLAS.altas = (t) => {
    if (!al || al.idioma !== idioma) { cargarAltas(); if (!al) return [el("h1", { class: "compacto", text: t.titulo })]; }
    if (alHecho !== null) return [el("h1", { class: "compacto", text: t.titulo }), el("p", { class: "texto", text: formato(t.listo, { n: alHecho }) }),
      el("p", { class: "cb-copia", text: t.como }),
      el("div", { class: "acciones" }, el("button", { class: "boton principal", type: "button", text: T[idioma].herramientas.seguir, onclick: () => ir("herramientas") }))];
    const hechas = new Set(al.hechas || []);
    const filas = al.servicios.map((sv) => casilla(`al-${sv.id}`, sv.nombre, sv.para, hechas.has(sv.id) ? t.ya : sv.cuenta ? null : null,
      hechas.has(sv.id) || alElegidas.has(sv.id), (v) => { v ? alElegidas.add(sv.id) : alElegidas.delete(sv.id); pintarBotonAltas(); }));
    queueMicrotask(pintarBotonAltas);  // texto y estado del botón cuando ya está en pantalla
    const proveedor = (id, logo, nombre, detalle) => {
      const b = el("button", { class: `boton al-proveedor${alProveedor === id ? " elegido" : ""}`, type: "button", "aria-pressed": String(alProveedor === id),
        onclick: () => entrarCon(id) }, el("span", { class: "al-logo" }), el("span", { class: "al-nombre" }, el("b", { text: nombre }), detalle ? el("small", { text: detalle }) : null));
      b.querySelector(".al-logo").innerHTML = logo;
      return b;
    };
    return [el("h1", { class: "compacto", text: t.titulo }), el("p", { class: "texto", text: t.texto }),
      el("div", { class: "cb-lista al-lista", id: "cb-lista" }, el("ul", {}, ...filas)),
      el("div", { class: "al-proveedores" },
        proveedor("google", LOGO_GOOGLE, t.google, null),
        proveedor("microsoft", LOGO_MICROSOFT, t.microsoft, t.microsoft_detalle)),
      el("p", { class: "detalle al-ayuda", text: alProveedor === "microsoft" ? t.abierto_microsoft : alProveedor === "google" ? t.abierto_google : t.como }),
      el("p", { class: "nota", id: "nota" }),
      el("div", { class: "acciones" },
        el("button", { class: "boton principal", id: "al-si", type: "button", text: "", onclick: guardarAltas }),
        el("button", { class: "boton", type: "button", text: t.saltar, onclick: () => ir("herramientas") }))];
  };
  const LOGO_GOOGLE = '<svg viewBox="0 0 48 48" aria-hidden="true"><path fill="#EA4335" d="M24 9.5c3.5 0 6.6 1.2 9.1 3.6l6.8-6.8C35.8 2.4 30.3 0 24 0 14.6 0 6.6 5.4 2.6 13.2l7.9 6.1C12.4 13.6 17.7 9.5 24 9.5z"/><path fill="#4285F4" d="M46.5 24.5c0-1.6-.1-3.1-.4-4.5H24v9h12.7c-.6 2.9-2.2 5.4-4.7 7.1l7.6 5.9c4.4-4.1 6.9-10.1 6.9-17.5z"/><path fill="#FBBC05" d="M10.5 28.7c-.5-1.4-.8-3-.8-4.7s.3-3.3.8-4.7l-7.9-6.1C.9 16.5 0 20.1 0 24s.9 7.5 2.6 10.8l7.9-6.1z"/><path fill="#34A853" d="M24 48c6.5 0 11.9-2.1 15.9-5.8l-7.6-5.9c-2.1 1.4-4.8 2.3-8.3 2.3-6.3 0-11.6-4.1-13.5-9.8l-7.9 6.1C6.6 42.6 14.6 48 24 48z"/></svg>';
  const LOGO_MICROSOFT = '<svg viewBox="0 0 48 48" aria-hidden="true"><path fill="#F25022" d="M2 2h21v21H2z"/><path fill="#7FBA00" d="M25 2h21v21H25z"/><path fill="#00A4EF" d="M2 25h21v21H2z"/><path fill="#FFB900" d="M25 25h21v21H25z"/></svg>';
  async function entrarCon(id) {
    alProveedor = id;
    const a = api();
    try { if (a) await a.altas_entrar(id); } catch (e) { /* si no se abre, Nexo lo intentará igual al hacer las altas */ }
    ir("altas", true);
  }
  async function cargarAltas() {
    const a = api();
    if (!a) return;
    const pedido = idioma;
    try { al = await a.altas_catalogo(pedido); } catch (e) { return; }
    al.idioma = pedido;
    if (!alProveedor && al.proveedor) alProveedor = al.proveedor;
    if (!alElegidas) alElegidas = new Set(al.servicios.map((sv) => sv.id).filter((i) => !(al.hechas || []).includes(i)));
    if (pantalla === "altas") { ir("altas", true); pintarBotonAltas(); }
  }
  function pintarBotonAltas() {
    const b = $("al-si"); if (!b) return;
    const t = T[idioma].altas;
    b.textContent = formato(t.boton, { n: alElegidas.size }); b.disabled = !alElegidas.size || !alProveedor;
    $("nota").textContent = "";  // «como», justo encima, ya dice que elija cuenta
  }
  async function guardarAltas() {
    const a = api();
    let r = { pendientes: alElegidas.size };
    try { if (a) r = await a.altas_guardar([...alElegidas], alProveedor, (datos && datos.correo) || ""); } catch (e) { /* se puede repetir */ }
    alHecho = r.pendientes; ir("altas", true);
  }

  // ---- paso 9: herramientas de Claude (complementos y MCP, las instala complementos.py) ----
  const NOMBRE_H = { superpowers: "Superpowers", "claude-seo": "Claude SEO", egm: "Elephant Goldfish", legal: "Legal",
    "litigation-legal": "Litigation legal", "search-console": "Search Console", playwright: "Playwright" };
  let hr = null, hrElegidas = null, hrEstado = null, hrVigilando = false;
  PANTALLAS.herramientas = (t) => {
    if (!hr || hr.idioma !== idioma) { cargarHerramientas(); if (!hr) return [el("h1", { class: "compacto", text: t.titulo })]; }
    if (hrEstado) {
      const est = hrEstado.estados || {}, ids = Object.keys(est), fallos = ids.filter((i) => est[i] === "fallo").length;
      const texto = !hrEstado.terminado ? t.texto_instalando : fallos ? formato(fallos === 1 ? t.texto_fallos_uno : t.texto_fallos, { n: fallos })
        : formato(t.texto_listo, { n: ids.length });
      return [el("h1", { class: "compacto", text: hrEstado.terminado ? t.titulo : t.titulo_instalando }), el("p", { class: "texto", text: texto }),
        el("ul", { class: "pasos-lista cb-lista", id: "hr-lista" }, ...filasHerramientas(t)),
        el("div", { class: "acciones", hidden: hrEstado.terminado ? null : "" },
          el("button", { class: "boton principal", type: "button", text: t.seguir, onclick: () => ir("listo") })),
        el("p", { class: "nota", id: "nota" })];
    }
    const filas = hr.lista.map((h) => casilla(`hr-${h.id}`, NOMBRE_H[h.id] || h.id, h.para, null, hrElegidas.has(h.id),
      (v) => { v ? hrElegidas.add(h.id) : hrElegidas.delete(h.id); const b = $("hr-si"); b.textContent = formato(t.boton, { n: hrElegidas.size }); b.disabled = !hrElegidas.size; }));
    return [el("h1", { class: "compacto", text: t.titulo }), el("p", { class: "texto", text: t.texto }),
      el("ul", { class: "cb-resumen hr-chips", id: "hr-chips", "aria-label": t.sabe_titulo },
        el("li", { class: "titulo", text: t.sabe_titulo }), ...t.sabe.map((s) => el("li", { class: "tiene", text: s.nombre }))),
      el("div", { class: "cb-lista", id: "cb-lista" }, el("ul", { class: "cb-arriba" }, ...filas),
        el("section", { class: "cb-grupo hr-sabe" }, el("h2", { text: t.sabe_titulo }),  // lo que ya trae (cerebro y Nexo)
          el("ul", {}, ...t.sabe.map((s) => el("li", { class: "cb-fila suya" }, el("label", {},
            el("span", { class: "cosa" }, el("b", { text: s.nombre }), el("small", { text: s.para })))))))),
      el("div", { class: "acciones" },
        el("button", { class: "boton principal", id: "hr-si", type: "button", text: formato(t.boton, { n: hrElegidas.size }), onclick: instalarHerramientas }),
        el("button", { class: "boton", type: "button", text: t.saltar, onclick: () => ir("listo") })),
      el("p", { class: "nota", id: "nota" })];
  };
  async function cargarHerramientas() {
    const a = api();
    if (!a) return;
    const pedido = idioma;
    try { hr = { lista: await a.herramientas_catalogo(pedido), idioma: pedido }; } catch (e) { return; }
    if (!hrElegidas) hrElegidas = new Set(hr.lista.map((h) => h.id));
    if (pantalla === "herramientas") ir("herramientas", true);
  }
  function filasHerramientas(t) {
    const para = Object.fromEntries(hr.lista.map((h) => [h.id, h.para])), est = hrEstado.estados || {};
    return Object.keys(est).map((id) => filaPrep(`hr-${id}`, NOMBRE_H[id] || id, est[id], t.estados[est[id]], para[id]));
  }
  async function instalarHerramientas() {
    const a = api();
    if (!a || hrVigilando) return;
    hrVigilando = true;
    hrEstado = await a.herramientas_instalar([...hrElegidas]);
    ir("herramientas", true);
    while (!hrEstado.terminado) {
      await espera(700);
      try { hrEstado = await a.herramientas_estado(); } catch (e) { continue; }
      const l = $("hr-lista");
      if (pantalla === "herramientas" && l) for (const f of filasHerramientas(T[idioma].herramientas)) {
        const vieja = $(f.id); if (!vieja) l.append(f); else if (vieja.className !== f.className) vieja.replaceWith(f);
      }
    }
    hrVigilando = false;
    if (pantalla === "herramientas") { ir("herramientas", true); hablarDespues("herramientas_listo"); }
  }

  // ---- paso 10: lo que puede hacer Nexo (con «Saltar») y abrir Nexo ----
  let diapo = 0;
  PANTALLAS.listo = (t) => {
    const n = t.diapos.length;
    if (diapo >= n) return [el("img", { class: "logo-grande", src: "nexo-512.png", alt: "" }), el("h1", { text: t.titulo }),
      el("p", { class: "texto", text: t.texto }),
      el("div", { class: "acciones" }, el("button", { class: "boton principal", type: "button", text: t.boton, onclick: abrirNexo })),
      el("p", { class: "nota", id: "nota" })];
    const d = t.diapos[diapo];
    return [el("p", { class: "diapo-num", text: `${diapo + 1} / ${n}` }), el("h1", { text: d.titulo }), el("p", { class: "texto", text: d.texto }),
      el("ol", { class: "puntos-diapo", "aria-hidden": "true" }, ...t.diapos.map((_, i) => el("li", { class: i === diapo ? "actual" : i < diapo ? "visto" : "" }))),
      el("div", { class: "acciones" },
        el("button", { class: "boton principal", type: "button", text: diapo === n - 1 ? t.boton : t.siguiente,
          onclick: () => { if (diapo === n - 1) abrirNexo(); else { diapo++; ir("listo", true); hablarDespues(VOZ.listo()); } } }))];  // sin «Saltar»: que todos sepan lo que hace
  };
  FOTO.listo = "listo";
  VOZ.listo = () => {
    if (diapo === 0 && !listoEmpezado) { setTimeout(() => hablarDespues("listo_1"), 60); return "listo"; }  // la entrada y luego la 1
    return diapo < T[idioma].listo.diapos.length ? `listo_${diapo + 1}` : "-";
  };
  let listoEmpezado = false;
  function pasarDiapo() {  // solo si acaba de sonar la frase de la diapositiva que está a la vista
    const n = T[idioma].listo.diapos.length, v = $("voz");
    if (pantalla !== "listo" || diapo > n - 1 || !v.src.includes(`/listo_${diapo + 1}.mp3`)) return;
    const esta = diapo;
    if (diapo === n - 1) {  // acabada la explicación, Nexo se abre solo (con el código para enlazar el móvil a la vista)
      setTimeout(() => { if (pantalla === "listo" && diapo === esta) abrirNexo(); }, PAUSA_DIAPO);
      return;
    }
    setTimeout(() => { if (pantalla === "listo" && diapo === esta) { diapo++; ir("listo", true); hablar(VOZ.listo()); } }, PAUSA_DIAPO);
  }
  // al pasar de diapositiva la frase que suena se termina (hablarDespues); las fotos se van turnando
  const FOTOS_LISTO = ["control", "explica1", "programas", "explica2", "explica3", "explica4", "explica5", "explica1", "cerebro"];  // la última, sin ningún código: el de verdad sale en Nexo
  const fotoListo = () => (diapo < T[idioma].listo.diapos.length ? FOTOS_LISTO[diapo % FOTOS_LISTO.length] : "listo");
  let abriendoNexo = false;
  async function abrirNexo() {
    if (abriendoNexo) return;
    abriendoNexo = true;
    const n = $("nota"); if (n) n.textContent = T[idioma].listo.abriendo;
    const a = api();
    try { if (a) await a.abrir_nexo(); } catch (e) { /* lo abre igual al arrancar */ }
    await espera(2500);
    if (a) a.cerrar();
  }

  // ---- «Dejarlo como estaba» en la bienvenida: solo si ya hay una copia de un instalado anterior ----
  let rsMomento = null, rsSeguro = null;
  function bloqueRestablecer(t) {
    const r = t.restablecer;
    if (!rsMomento) return null;
    const m = /^(\d{4})-(\d{2})-(\d{2})_(\d{2})(\d{2})/.exec(rsMomento);
    const fecha = m ? new Date(+m[1], m[2] - 1, +m[3], +m[4], +m[5]).toLocaleString(idioma, { day: "numeric", month: "long", year: "numeric", hour: "2-digit", minute: "2-digit" }) : rsMomento;
    const boton = el("button", { class: "boton enlace", id: "rs-boton", type: "button", text: r.boton });
    boton.onclick = async () => {
      if (!rsSeguro) { boton.textContent = r.seguro; boton.classList.add("peligro");
        rsSeguro = setTimeout(() => { rsSeguro = null; boton.textContent = r.boton; boton.classList.remove("peligro"); }, 5000); return; }
      clearTimeout(rsSeguro); rsSeguro = null; boton.disabled = true; boton.classList.remove("peligro");
      const nota = $("rs-nota"); nota.textContent = r.haciendo;
      const a = api(); let e = { estado: "fallo" };
      try { e = await a.restablecer(); while (e.estado === "haciendo") { await espera(800); e = await a.restablecer_estado(); } } catch (er) { e = { estado: "fallo" }; }
      nota.textContent = e.estado === "hecho" ? r.hecho : r.fallo; boton.disabled = false; boton.textContent = r.boton;
    };
    return el("div", { class: "rs-inicio" }, el("p", { class: "detalle", text: formato(r.texto, { fecha }) }), boton, el("p", { class: "nota rs-nota", id: "rs-nota" }));
  }
  const bienvenidaSola = PANTALLAS.bienvenida;
  PANTALLAS.bienvenida = (t) => {
    if (rsMomento === null) { rsMomento = ""; const a = api(); if (a) a.restablecer_hay().then((m) => { rsMomento = m || ""; if (rsMomento && pantalla === "bienvenida") ir("bienvenida", true); }).catch(() => {}); }
    return [...bienvenidaSola(t), bloqueRestablecer(T[idioma])];
  };

  // ---- paso 3: copia de seguridad y programas (lo hacen copia.py y programas.py por detrás) ----
  let prep = null;
  const CLASE = { pendiente: "pendiente espera", haciendo: "pendiente", instalando: "pendiente", hecha: "bien", hecho: "bien",
    nada: "bien", pagina: "falta", fallo: "aviso" };
  function filaPrep(id, nombre, estado, texto, para = T[idioma].programas.para[id]) {  // con para qué sirve (punto 15)
    return el("li", { class: `fila ${CLASE[estado] || "pendiente"}`, id: `p-${id}` },
      el("span", { class: "punto", "aria-hidden": "true" }),
      el("span", { class: "que" }, el("span", { class: "cosa" }, el("b", { text: nombre }), para ? el("small", { text: para }) : null),
        el("span", { class: "valor", text: texto })));
  }
  function filasPrep(t) {
    const e = prep || { copia: "pendiente", lista: [], estados: {} }, items = T[idioma].informe.items;
    const filas = [filaPrep("copia", t.copia.nombre, e.copia, t.copia[e.copia])];
    for (const id of e.lista) filas.push(filaPrep(id, items[id].nombre, e.estados[id], t.estados[e.estados[id]]));
    if (e.terminado && !e.lista.length) filas.push(filaPrep("todos", T[idioma].informe.grupos.programas, "hecho", t.sin_programas));
    return filas;
  }
  async function preparar() {
    const a = api();
    if (!a) return;
    let antes = null;
    prep = await a.preparar();
    while (true) {
      const t = T[idioma].programas;
      if (prep.actual && prep.actual !== antes) hablarDespues(`voz_${prep.actual}`);  // explica cada programa al empezar
      antes = prep.actual;
      if (pantalla === "programas") {
        const lista = $("prep-lista"); if (lista) lista.replaceChildren(...filasPrep(t));
      }
      if (prep.terminado) break;
      await espera(700);
      try { prep = await a.estado_preparar(); } catch (e) { /* sigue preguntando */ }
    }
    if (pantalla === "programas") { ir("programas", true); hablarDespues(VOZ.programas()); }  // texto final, botón y voz de «listo»
  }

  // ---- análisis del ordenador (lo hace analisis.py; aquí se pinta según llega) ----
  let orden = [], resultados = {}, resumen = {}, analizando = false;
  const GRUPOS = ["equipo", "programas", "ia"];
  const formato = (plantilla, datos) => String(plantilla || "").replace(/\{(\w+)\}/g, (_, k) => (datos[k] ?? ""));

  function fila(id, final) {
    const t = T[idioma].informe, r = resultados[id], it = t.items[id];
    let valor = "", estado = "pendiente";
    if (r) {
      estado = r.estado;
      const plantilla = id === "ias" && r.estado === "bien" && !r.datos.cuantas ? it.vacio : it[r.estado];
      valor = formato(plantilla, r.datos);
    }
    return el("li", { class: `fila ${estado}`, id: `f-${id}` },
      el("span", { class: "punto", "aria-hidden": "true" }),
      el("span", { class: "que" }, el("span", { class: "nombre", text: it.nombre }), el("span", { class: "valor", text: valor || "…" })),
      final && r && r.estado !== "bien" ? el("span", { class: "chapa", text: (r.estado === "falta" && it.chapa_falta) || t.estados[r.estado] }) : null);
  }

  function rejilla(final) {
    const t = T[idioma].informe, ids = orden.length ? orden : Object.keys(t.items);
    return el("div", { class: "rejilla" + (final ? " final" : "") }, ...GRUPOS.map((g) => {
      const suyos = ids.filter((id) => (resultados[id] ? resultados[id].grupo : grupoDe(id)) === g);
      return el("section", { class: `grupo ${g}` }, el("h2", { text: t.grupos[g] }),
        el("ul", {}, ...suyos.map((id) => fila(id, final))));
    }));
  }
  const grupoDe = (id) => ({ vscode: 1, claude: 1, python: 1, git: 1, node: 1, ffmpeg: 1 }[id] ? "programas" : ["ias", "cerebro"].includes(id) ? "ia" : "equipo");

  const espera = (ms) => new Promise((r) => setTimeout(r, ms));
  async function analizar() {
    analizando = true;
    const a = api();
    orden = a ? await a.comprobaciones() : Object.keys(T[idioma].informe.items);
    if (pantalla === "analisis") $("pantalla").querySelector(".rejilla").replaceWith(rejilla(false));
    for (const id of orden) {
      const inicio = Date.now();
      let r;
      try { r = a ? await a.comprobar(id) : null; } catch (e) { r = null; }
      resultados[id] = r || { id, grupo: grupoDe(id), estado: "aviso", datos: {} };
      await espera(Math.max(0, 260 - (Date.now() - inicio)));  // que se vea avanzar fila a fila
      const vieja = document.getElementById(`f-${id}`);
      if (vieja) vieja.replaceWith(fila(id, false));
    }
    try { resumen = a ? await a.resumen() : { instalar: [], avisos: [] }; } catch (e) { resumen = { instalar: [], avisos: [] }; }
    analizando = false;
    await espera(700);
    if (pantalla === "analisis") ir("informe");
  }

  function ir(nombre, callado = false) {  // callado: repintar sin volver a decir lo de la pantalla
    if (!PANTALLAS[nombre]) { const n = $("nota"); if (n) n.textContent = "…"; return; }  // los pasos siguientes aún no están
    pantalla = nombre;
    const t = T[idioma][nombre], m = $("pantalla");
    m.replaceChildren(el("div", { class: "entra" }, ...PANTALLAS[nombre](t)));
    foto(nombre === "listo" ? fotoListo() : FOTO[nombre] || nombre); pintarPasos(PASO[nombre] || nombre);
    if (!callado) hablar(VOZ[nombre] ? VOZ[nombre]() : nombre);
    if (nombre === "listo") listoEmpezado = true;
    const b = m.querySelector(".boton.principal"); if (b) b.focus({ preventScroll: true });
  }

  // ---- idioma ----
  function ponerIdioma(i) {
    idioma = T[i] ? i : "en";
    document.documentElement.lang = idioma;
    for (const b of document.querySelectorAll(".idiomas button")) b.setAttribute("aria-pressed", String(b.dataset.idioma === idioma));
    $("b-minimizar").title = T[idioma].minimizar; $("b-minimizar").setAttribute("aria-label", T[idioma].minimizar);
    $("b-cerrar").title = T[idioma].cerrar; $("b-cerrar").setAttribute("aria-label", T[idioma].cerrar);
    pintarVoz(); ir(pantalla);
  }
  for (const b of document.querySelectorAll(".idiomas button")) b.onclick = () => ponerIdioma(b.dataset.idioma);
  $("b-minimizar").onclick = () => api() && api().minimizar();
  $("b-cerrar").onclick = () => (api() ? api().cerrar() : window.close());

  // ---- arranque ----
  async function empezar() {
    T = await (await fetch("textos.json")).json();
    let i = (navigator.language || "en").slice(0, 2);
    try { if (api()) i = await api().idioma(); } catch (e) { /* el del navegador */ }
    ponerIdioma(i);
  }
  if (window.pywebview) empezar(); else window.addEventListener("pywebviewready", empezar, { once: true });
  setTimeout(() => { if (!T) empezar(); }, 1500);  // abierto fuera del lanzador (pruebas en el navegador)
})();
