"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  const { tr } = window.textos;
  const ESTADOS = ["reposo", "escuchando", "pensando", "hablando"];
  const ARREGLOS = ["temporales", "papelera"];
  let tecla = "Ctrl+F12", hayMicro = false, escuchaActiva = false;
  window.textos.aplicar();
  const U = { cpu: [70, 80], gpu: [75, 85], disco: [45, 50] };
  let ws = null;
  let microfono = false;
  let palabra = "nexo";

  // marcas del núcleo (60 rayitas, más largas cada 5)
  const marcas = $("marcas");
  for (let i = 0; i < 60; i++) {
    const a = (i / 60) * Math.PI * 2, largo = i % 5 === 0 ? 14 : 6, r = 194;
    const l = document.createElementNS("http://www.w3.org/2000/svg", "line");
    l.setAttribute("x1", 200 + Math.cos(a) * r); l.setAttribute("y1", 200 + Math.sin(a) * r);
    l.setAttribute("x2", 200 + Math.cos(a) * (r - largo)); l.setAttribute("y2", 200 + Math.sin(a) * (r - largo));
    marcas.appendChild(l);
  }

  function nivel(v, [aviso, grave]) {
    if (v == null) return "";
    return v >= grave ? "grave" : v >= aviso ? "aviso" : "ok";
  }
  function anillo(id, pct, niv) {
    const el = $(id);
    const p = Math.max(0, Math.min(100, pct || 0));
    el.style.strokeDasharray = `${p} ${100 - p}`;
    el.dataset.nivel = niv || "";
  }
  function li(html) { const e = document.createElement("li"); e.innerHTML = html; return e; }
  function esc(t) { return String(t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }
  function velocidad(kbs) { return kbs >= 1024 ? `${(kbs / 1024).toFixed(1).replace(".", ",")} MB/s` : `${Math.round(kbs)} KB/s`; }

  function reloj() {
    const d = new Date();
    $("hora").textContent = d.toLocaleTimeString(window.textos.locale(), { hour: "2-digit", minute: "2-digit" });
    $("fecha").textContent = d.toLocaleDateString(window.textos.locale(), { weekday: "long", day: "numeric", month: "long" });
  }
  reloj(); setInterval(reloj, 10000);

  function pintarDatos(d) {
    const t = d.temperaturas || {};
    const reciente = !!t.reciente;
    for (const [id, v, u] of [["m-cpu", t.cpu, U.cpu], ["m-gpu", t.gpu, U.gpu]]) {
      $(id).querySelector(".valor").textContent = reciente && v != null ? v : "--";
      $(id).dataset.nivel = reciente ? nivel(v, u) : "";
    }
    $("nota-temps").hidden = reciente;
    const dt = $("discos-temp"); dt.replaceChildren();
    for (const [n, v] of Object.entries(reciente ? t.discos || {} : {})) {
      const e = li(`<span>${esc(n)}</span><b>${v} °C</b>`);
      e.dataset.nivel = nivel(v, U.disco);
      dt.appendChild(e);
    }
    anillo("a-temp", reciente ? t.cpu : 0, reciente ? nivel(t.cpu, U.cpu) : "");
    anillo("a-ram", d.ram_uso, nivel(d.ram_uso, [80, 90]));
    anillo("a-cpu", d.cpu_uso, "");

    $("u-cpu").value = d.cpu_uso; $("u-cpu-t").textContent = `${Math.round(d.cpu_uso)} %`;
    $("u-ram").value = d.ram_uso; $("u-ram-t").textContent = tr("pc.ram_de", { pct: Math.round(d.ram_uso), total: d.ram_total_gb });
    $("u-bajada").textContent = velocidad(d.red.bajada_kbs); $("u-subida").textContent = velocidad(d.red.subida_kbs);
    const dl = $("discos-libre"); dl.replaceChildren();
    for (const k of d.discos || []) {
      const e = li(`<b>${esc(k.letra)}</b><meter min="0" max="100" low="15" optimum="100" value="${k.pct_libre}"></meter><span>${Math.round(k.libre_gb)} GB</span>`);
      dl.appendChild(e);
    }
  }

  function pintarAvisos(avisos) {
    const ul = $("avisos"); ul.replaceChildren();
    for (const a of avisos) {
      const e = document.createElement("li");
      e.className = "aviso"; e.dataset.nivel = a.nivel;
      const t = document.createElement("span"); t.className = "texto"; t.textContent = a.texto; e.appendChild(t);
      if (a.arreglo && ARREGLOS.includes(a.arreglo)) {
        const b = document.createElement("button");
        b.className = "boton"; b.type = "button"; b.textContent = tr(`arreglo.${a.arreglo}`);
        b.onclick = () => enviar({ tipo: "arreglar", arreglo: a.arreglo });
        e.appendChild(b);
      }
      ul.appendChild(e);
    }
  }

  function vaciarConversacion() {
    const ol = $("mensajes"); ol.replaceChildren();
    const e = document.createElement("li"); e.className = "vacio";
    e.textContent = tr("conv.vacio");
    ol.appendChild(e);
  }

  function anadirMensaje(m) {
    const ol = $("mensajes");
    ol.querySelector(".vacio")?.remove();
    const e = document.createElement("li"); e.dataset.quien = m.quien;
    e.textContent = m.texto;
    const h = document.createElement("span"); h.className = "hora";
    h.textContent = `${m.quien === "tu" ? tr("conv.tu") : "Nexo"}${m.origen === "movil" ? tr("conv.movil") : ""}, ${m.hora || ""}`;
    e.appendChild(h);
    ol.appendChild(e);
    ol.scrollTop = ol.scrollHeight;
    return e;
  }

  function pedirConfirmacion(m) {
    const ultimo = [...$("mensajes").children].reverse().find((x) => x.dataset.quien === "nexo");
    if (!ultimo) return;
    const caja = document.createElement("div"); caja.className = "confirmacion";
    const si = document.createElement("button"); si.className = "boton principal"; si.type = "button"; si.textContent = tr("b.si");
    const no = document.createElement("button"); no.className = "boton"; no.type = "button"; no.textContent = tr("b.no");
    si.onclick = () => { caja.remove(); enviar({ tipo: "confirmar", arreglo: m.arreglo }); };
    no.onclick = () => caja.remove();
    caja.append(si, no); ultimo.appendChild(caja);
  }

  function ponerEstado(v) {
    $("nucleo").dataset.estado = v;
    $("estado-texto").textContent = ESTADOS.includes(v) ? tr(`estado.${v}`) : v;
  }

  function ponerMicro(hay, escucha) {
    microfono = hay; hayMicro = hay; escuchaActiva = escucha;
    const nombre = palabra[0].toUpperCase() + palabra.slice(1);
    $("b-escucha").disabled = !hay;
    $("b-escucha").setAttribute("aria-pressed", escucha ? "true" : "false");
    $("b-escucha").textContent = tr("b.escucha", { palabra: nombre });
    $("ayuda").textContent = hay
      ? (escucha ? tr("ayuda.escucha", { palabra: nombre }) : tr("ayuda.tecla", { tecla }))
      : tr("ayuda.sin_micro");
  }

  function enviar(m) { if (ws && ws.readyState === 1) ws.send(JSON.stringify(m)); }

  // ----- pestañas -----
  let vista = "nexo";
  try { vista = localStorage.getItem("nexo-vista") === "vscode" ? "vscode" : "nexo"; } catch (e) { /* sin almacenamiento */ }
  function ponerVista(v, avisar = true) {
    vista = v;
    document.body.dataset.vista = v;
    document.querySelectorAll(".muelle .icono").forEach((b) => b.setAttribute("aria-pressed", b.dataset.vista === v ? "true" : "false"));
    try { localStorage.setItem("nexo-vista", v); } catch (e) { /* nada */ }
    if (avisar) enviar({ tipo: "vista", valor: v });
    if (v === "vscode") ponerTrabajo(trabajandoVs);
  }
  document.querySelectorAll(".muelle .icono").forEach((b) => { b.onclick = () => ponerVista(b.dataset.vista); });

  // ----- VS Code: chat, cuenta, uso y código en directo -----
  let trabajandoVs = false;
  const MAX_CHAT = 160;
  function pasoTexto(e) { return e.tipo === "codigo" ? tr("cod.escribiendo", { fichero: e.fichero || tr("cod.codigo") }) : e.texto; }
  function anadirVs(e) {
    if (e.tipo === "titulo") { $("vs-titulo").textContent = e.texto; return; }
    const ol = $("vs-mensajes");
    ol.querySelector(".vacio")?.remove();
    const li = document.createElement("li");
    li.dataset.quien = e.tipo === "tu" ? "tu" : e.tipo === "claude" ? "claude" : "paso";
    li.textContent = e.tipo === "tu" || e.tipo === "claude" ? e.texto : pasoTexto(e);
    ol.appendChild(li);
    while (ol.children.length > MAX_CHAT) ol.firstElementChild.remove();
  }
  function marcaTrabajo() {
    const ol = $("vs-mensajes");
    ol.querySelector(".trabajando")?.remove();
    if (trabajandoVs) {
      const li = document.createElement("li"); li.className = "trabajando"; li.textContent = tr("vs.trabajando");
      ol.appendChild(li);
    }
    ol.scrollTop = ol.scrollHeight;
  }
  function ponerTrabajo(t) {
    trabajandoVs = t;
    marcaTrabajo();
    if (vista === "vscode" && ["reposo", "pensando"].includes($("nucleo").dataset.estado)) {
      $("nucleo").dataset.estado = t ? "pensando" : "reposo";
      $("estado-texto").textContent = tr(t ? "estado.trabajando" : "estado.reposo");
    }
  }
  function vaciarVs() {
    const ol = $("vs-mensajes"); ol.replaceChildren();
    const li = document.createElement("li"); li.className = "vacio";
    li.textContent = tr("vs.vacio");
    ol.appendChild(li);
  }

  // Pantallita de código: lo que Claude escribe aparece letra a letra (cada trozo tarda como mucho unos 6 s)
  const colaCodigo = [];
  let escribiendo = false;
  function esperaCodigo() {
    $("cod-texto").replaceChildren(Object.assign(document.createElement("span"), { className: "espera", textContent: tr("cod.espera") }));
    $("cod-fichero").textContent = "";
  }
  function encolarCodigo(e) {
    if (!e.texto) return;
    colaCodigo.push(e);
    if (colaCodigo.length > 6) colaCodigo.shift();
    if (!escribiendo) siguienteCodigo();
  }
  function siguienteCodigo() {
    const e = colaCodigo.shift();
    if (!e) { escribiendo = false; return; }
    escribiendo = true;
    $("cod-fichero").textContent = e.fichero || "";
    const el = $("cod-texto"); el.textContent = "";
    const texto = e.texto, total = texto.length;
    const porPaso = Math.max(1, Math.ceil(total / 360));  // ~360 pasos de 16 ms
    let i = 0;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduce) { el.textContent = texto.split("\n").slice(-40).join("\n"); setTimeout(siguienteCodigo, 1500); return; }
    (function paso() {
      i = Math.min(total, i + porPaso);
      el.textContent = texto.slice(0, i).split("\n").slice(-40).join("\n");
      if (i < total) requestAnimationFrame(paso);
      else setTimeout(siguienteCodigo, 1200);
    })();
  }

  function nivelUso(p) { return p == null ? "" : p >= 90 ? "grave" : p >= 70 ? "aviso" : ""; }
  function medidor(id, d) {
    const g = $(id), p = d ? Math.max(0, Math.min(100, d.pct)) : 0;
    const arco = g.querySelector(".dato");
    arco.style.strokeDasharray = `${p} ${100 - p}`;
    g.dataset.nivel = d ? nivelUso(d.pct) : "";
    g.querySelector(".pct").textContent = d ? `${d.pct} %` : "--";
    g.querySelector(".renueva").textContent = !d ? tr("uso.sin") : d.renovada ? tr("uso.renovada") : tr("uso.renueva", { cuando: d.renueva });
  }
  function pintarCuenta(m) {
    const c = m.cuenta || {};
    $("c-metodo").textContent = c.metodo || "--";
    $("c-correo").textContent = c.correo || "--";
    $("c-org").textContent = c.organizacion || "--";
    $("c-plan").textContent = c.plan || "--";
    medidor("g-sesion", m.uso && m.uso.sesion);
    medidor("g-semana", m.uso && m.uso.semana);
    $("nota-uso").textContent = m.uso && m.uso.hora ? tr("uso.hora", { hora: m.uso.hora }) : tr("uso.error");
  }
  function nombreModelo(m) {
    if (!m) return "--";
    const x = /claude-(opus|sonnet|haiku|fable)-(\d+)-(\d+)/.exec(m);
    return x ? `${x[1][0].toUpperCase() + x[1].slice(1)} ${x[2]}.${x[3]}` : m;
  }

  function conectar() {
    ws = new WebSocket(`ws://${location.host}/ws`);
    ws.onopen = () => {
      $("conexion").textContent = tr("con.ok"); $("conexion").dataset.ok = "si";
      if (location.hash === "#vincular") { history.replaceState(null, "", "/"); enviar({ tipo: "vincular" }); }
      ponerVista(vista);
    };
    ws.onclose = () => {
      $("conexion").textContent = tr("con.reintento"); $("conexion").dataset.ok = "no";
      setTimeout(conectar, 2000);
    };
    ws.onmessage = (ev) => {
      const m = JSON.parse(ev.data);
      switch (m.tipo) {
        case "inicio":
          palabra = m.palabra || palabra;
          tecla = m.tecla || tecla;
          if (m.idioma && window.textos.ponerIdioma(m.idioma)) { reloj(); vaciarVs(); esperaCodigo(); }
          vaciarConversacion(); m.historial.forEach(anadirMensaje);
          ponerEstado(m.estado); ponerMicro(m.microfono, m.escucha);
          $("viendo").hidden = !m.viendo; break;
        case "datos": pintarDatos(m.datos); break;
        case "analisis": pintarAvisos(m.avisos); break;
        case "mensaje": anadirMensaje(m); break;
        case "confirmar": pedirConfirmacion(m); break;
        case "estado": ponerEstado(m.valor); break;
        case "escucha": ponerMicro(microfono, m.activo); break;
        case "olvidado": vaciarConversacion(); break;
        case "vscode_inicio": {
          vaciarVs();
          $("vs-titulo").textContent = m.titulo || "";
          $("c-modelo").textContent = nombreModelo(m.modelo);
          m.eventos.forEach(anadirVs);
          const ultimoCodigo = [...m.eventos].reverse().find((e) => e.tipo === "codigo");
          if (ultimoCodigo) { $("cod-fichero").textContent = ultimoCodigo.fichero || ""; $("cod-texto").textContent = ultimoCodigo.texto.split("\n").slice(-40).join("\n"); }
          else esperaCodigo();
          ponerTrabajo(m.trabajando);
          break;
        }
        case "vscode":
          if (m.nueva) { vaciarVs(); $("vs-titulo").textContent = ""; }
          m.eventos.forEach((e) => { anadirVs(e); if (e.tipo === "codigo") encolarCodigo(e); });
          ponerTrabajo(m.trabajando);
          break;
        case "cuenta": pintarCuenta(m); break;
        case "pantalla":
          $("viendo").hidden = !m.activo;
          $("viendo").textContent = tr(m.donde === "tele" ? "viendo.tele" : m.donde === "ordenador" ? "viendo.ordenador" : "viendo.movil");
          break;
        case "qr":
          $("qr-imagen").innerHTML = m.svg;  // SVG generado por el propio servidor de Nexo
          $("qr-direccion").textContent = m.direccion.replace("https://", "");
          $("qr-codigo").textContent = m.codigo || "";
          $("d-qr").showModal();
          break;
      }
    };
  }

  $("f-escribir").addEventListener("submit", (e) => {
    e.preventDefault();
    const t = $("entrada").value.trim();
    if (t) { enviar({ tipo: "texto", texto: t }); $("entrada").value = ""; }
  });
  $("f-vs").addEventListener("submit", (e) => {
    e.preventDefault();
    const t = $("vs-entrada").value.trim();
    if (t) { enviar({ tipo: "texto", texto: t }); $("vs-entrada").value = ""; }
  });
  $("b-hablar").onclick = () => enviar({ tipo: "hablar" });
  $("b-escucha").onclick = () => enviar({ tipo: "escucha", activo: $("b-escucha").getAttribute("aria-pressed") !== "true" });
  $("b-olvidar").onclick = () => enviar({ tipo: "olvidar" });
  $("b-vincular").onclick = () => enviar({ tipo: "vincular" });
  $("b-vincular-grande").onclick = () => enviar({ tipo: "vincular" });

  $("b-escucha").textContent = tr("b.escucha", { palabra: "Nexo" });
  vaciarConversacion();
  vaciarVs();
  esperaCodigo();
  ponerVista(vista, false);
  ponerEstado("reposo");
  conectar();
})();
