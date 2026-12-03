// Nexo en el PC: la misma app del móvil, pero a lo ancho. Cada pestaña del muelle cambia la pantalla entera, como en
// el móvil: Nexo (rotonda + Claude + las utilidades que añadas), IA, Ordenadores (lista + el principal), Servicios
// (un recuadro grande) y Utilidades (catálogo: lo que quitaste con la X y las utilidades nuevas, con su gráfico).
// Los recuadros se mueven por la franja de arriba y cambian de tamaño desde la esquina; cada pestaña guarda lo suyo.
// El apartado Pantalla no sale aquí: es para el móvil.
(() => {
  if (!document.body.classList.contains("modo-pc")) return;
  const $ = (id) => document.getElementById(id);
  const T = (k, es) => {  // textos: en Nexo Control salen traducidos (textos.js); aquí, en español
    try { const t = window.textos && window.textos.tr && window.textos.tr(`pc.${k}`); if (t && t !== `pc.${k}`) return t; } catch (e) { /* nada */ }
    return es;
  };
  const SIN = (t) => `<p class="nota">${esc(t)}</p>`;
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  // barra de título de Windows del mismo color que el fondo: que no se note
  let tema = document.querySelector('meta[name="theme-color"]');
  if (!tema) { tema = document.createElement("meta"); tema.name = "theme-color"; document.head.appendChild(tema); }
  tema.content = "#06141B";

  const movil = document.querySelector("main.movil");
  const lienzo = document.createElement("div");
  lienzo.className = "lienzo-pc"; lienzo.id = "lienzo-pc";  // no «lienzo»: ese es el de la pantalla remota (movil.css)
  movil.after(lienzo);
  const CLAVE = "nexo-pc-lugares-3", CLAVE_QUITADOS = "nexo-pc-quitados", CLAVE_UTILS = "nexo-pc-utilidades";
  const CLAVE_EXTRAS = "nexo-pc-extras";  // recuadros de otras pestañas puestos también en la de Nexo
  const REJILLA = 8, HUECO = 16;
  // La colocación se guarda en el navegador y también en el ordenador (pc/colocacion), para no perderla si cambia el
  // perfil de Chrome: al abrir se coge la más nueva de las dos; al cambiar algo se sube (un segundo después).
  const CLAVE_MOMENTO = "nexo-pc-momento";
  const momentoLocal = () => Number(localStorage.getItem(CLAVE_MOMENTO) || 0);
  const clavesLocales = () => {
    const c = {};
    for (let i = 0; i < localStorage.length; i++) {
      const k = localStorage.key(i);
      if (k && k.startsWith("nexo-pc-") && k !== CLAVE_MOMENTO) c[k] = localStorage.getItem(k);
    }
    return c;
  };
  let subirT = null;
  const subirColocacion = () => {
    clearTimeout(subirT);
    subirT = setTimeout(() => {
      fetch("pc/colocacion", { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ momento: momentoLocal(), claves: clavesLocales() }) }).catch(() => { /* se sube en el siguiente cambio */ });
    }, 1000);
  };
  try {  // síncrono a propósito: hay que tener la colocación antes de pintar nada (es local, tarda nada)
    const x = new XMLHttpRequest(); x.open("GET", "pc/colocacion", false); x.send();
    const s = x.status === 200 ? JSON.parse(x.responseText || "{}") : {};
    if (s.momento && s.claves && s.momento > momentoLocal()) {
      for (const [k, v] of Object.entries(s.claves)) if (k.startsWith("nexo-pc-")) localStorage.setItem(k, v);
      localStorage.setItem(CLAVE_MOMENTO, String(s.momento));
    } else if (Object.keys(clavesLocales()).length && (!s.momento || momentoLocal() > s.momento)) {
      if (!momentoLocal()) localStorage.setItem(CLAVE_MOMENTO, String(Date.now()));  // la de este navegador es la buena
      subirColocacion();
    }
  } catch (e) { /* sin conexión: se usa la del navegador */ }
  const leer = (k, def) => { try { return JSON.parse(localStorage.getItem(k) || "null") ?? def; } catch (e) { return def; } };
  const escribir = (k, v) => {
    try { localStorage.setItem(k, JSON.stringify(v)); localStorage.setItem(CLAVE_MOMENTO, String(Date.now())); } catch (e) { /* nada */ }
    subirColocacion();
  };

  // qué grupos de recuadros salen en cada pestaña (la «vista» que pone movil.js en <body data-vista>)
  const VISTAS = {
    vscode: { centro: "vscode", grupos: ["vscode"] },
    ia: { centro: "ia", grupos: ["ia"] },
    ordenadores: { centro: null, grupos: ["equipos", "anadir"] },  // un recuadro grande por ordenador
    pc: { centro: null, grupos: ["ordenadores", "pc"] },
    gastos: { centro: null, grupos: ["gastos"] },
    utilidades: { centro: null, grupos: ["catalogo"] },
  };
  // Planos de fábrica (las fotos del dueño): columnas con su ancho relativo y recuadros con su alto relativo.
  // Se aplican siempre al abrir el programa y con «Recolocar»; todo cabe en la pantalla, sin bajar.
  const PLANOS = {
    vscode: [
      { w: 1, c: [["util-nucleos", 1], ["util-velocidad", 1], ["util-red", 1]] },
      { w: 1, c: [["t-ajustes", 0.75], ["visualizador", 2.25]] },
      { w: 1.3, c: [["centro", 2], ["util-ram_procesos", 1]] },
      { w: 1, c: [["util-discos", 1], ["util-memoria", 0.8], ["util-temperaturas", 1.2]] },
      { w: 1, c: [["t-limites", 1.1], ["t-cuenta", 0.6], ["util-procesos", 1.3]] },
    ],
    ia: [
      { w: 1, c: [["util-reloj", 0.75], ["util-listas", 1.15], ["util-tiempo", 1.1]] },
      { w: 1.75, c: [["centro", 2.2], ["util-conversacion", 1]] },
      { w: 1.15, c: [["t-ia-uso", 1.1], ["t-ia-subir", 1], ["util-aparatos", 0.8]] },
    ],
    gastos: [
      { w: 1, c: [["g-v-claude", 0.95], ["g-v-resumen", 1.05], ["g-v-fijos", 1]] },
      { w: 1.1, c: [["g-v-pago", 1.15], ["g-v-permiso", 0.85]] },
      { w: 1.1, c: [["g-v-gratis", 1.6], ["util-gasto_ia", 1]] },
      { w: 1, c: [["util-ias", 1], ["g-v-soporte", 1]] },
    ],
  };
  const claveVista = (v) => (v === "nexo" ? "ordenadores" : VISTAS[v] ? v : "vscode");
  const NOMBRE_GRUPO = { vscode: "Nexo", ia: "IA", ordenadores: "Ordenadores", nexo: "Ordenadores", pc: "Ordenadores",
    gastos: "Servicios", util: "Nexo" };

  // ---- quitar Pantalla del muelle y poner Utilidades ----
  const muelle = document.querySelector(".muelle");
  const bPant = muelle.querySelector('.icono[data-vista="pantalla"]');
  if (bPant) bPant.remove();
  const bUtil = document.createElement("button");
  bUtil.className = "icono"; bUtil.type = "button"; bUtil.dataset.vista = "utilidades"; bUtil.setAttribute("aria-pressed", "false");
  bUtil.innerHTML = '<span class="baldosa"><svg viewBox="0 0 48 48" aria-hidden="true"><rect x="8" y="8" width="13" height="13" rx="2.5" fill="none" stroke="currentColor" stroke-width="3"/><rect x="27" y="8" width="13" height="13" rx="2.5" fill="none" stroke="currentColor" stroke-width="3"/><rect x="8" y="27" width="13" height="13" rx="2.5" fill="none" stroke="currentColor" stroke-width="3"/><path d="M33.5 27v13M27 33.5h13" stroke="currentColor" stroke-width="3" stroke-linecap="round"/></svg></span>'
    + `<span class="nombre">${esc(T("utilidades", "Utilidades"))}</span>`;
  muelle.appendChild(bUtil);
  bUtil.onclick = () => {
    document.body.dataset.vista = "utilidades";
    muelle.querySelectorAll(".icono").forEach((b) => b.setAttribute("aria-pressed", b === bUtil ? "true" : "false"));
  };

  // ---- la rotonda en el centro, con los números de arriba de cada pestaña ----
  const centro = document.createElement("section");
  centro.className = "ventana centro"; centro.dataset.id = "centro"; centro.dataset.grupo = "centro";
  const minis = {};
  for (const g of ["vscode", "nexo", "ia"]) {
    const m = document.querySelector(`.movil > .mini-temps.solo-${g}`);
    if (m) { m.classList.remove(`solo-${g}`); minis[g] = m; centro.appendChild(m); }
  }
  for (const sel of ["#b-nucleo", ".movil > .leyenda", "#b-oir", ".movil > .mandos:not(.solo-pc)", "#dicho", "#f-escribir"]) {
    const e = document.querySelector(sel);
    if (e) centro.appendChild(e);
  }

  // ---- Servicios repartido en recuadros (en el móvil es una lista larga). movil.js sigue pintando por id ----
  const secG = movil.querySelector('section[aria-labelledby="t-gastos"]');
  if (secG && $("g-servicios")) {
    const caja = (id, titulo, ...hijos) => {
      const s = document.createElement("section");
      s.className = "solo-gastos gastos g-caja"; s.id = id;
      const h = document.createElement("h2"); h.textContent = titulo;
      s.append(h, ...hijos.filter(Boolean));
      secG.before(s);
      return s;
    };
    const ulPago = $("g-servicios");
    const nuevaLista = () => { const u = document.createElement("ul"); u.className = "g-servicios g-copia"; return u; };
    const ulPermiso = nuevaLista(), ulGratis = nuevaLista();
    caja("g-v-claude", T("s_claude", "Uso de Claude"), $("g-claude"));
    caja("g-v-resumen", T("s_resumen", "Resumen de servicios"), $("g-resumen"), $("g-nota"), $("g-actualizar"));
    caja("g-v-pago", T("s_pago", "De pago: saldo y gasto"), ulPago);
    caja("g-v-fijos", T("s_fijos", "Gastos fijos al mes"), $("g-fijos") && $("g-fijos").closest(".tarjeta"));
    caja("g-v-permiso", T("s_permiso", "Sin permiso para leer el saldo"), ulPermiso);
    caja("g-v-gratis", T("s_gratis", "Gratis"), ulGratis);
    if ($("g-soporte")) caja("g-v-soporte", T("s_soporte", "Servicio técnico"), $("g-soporte"));
    const lic = document.createElement("div"); lic.className = "licencia"; lic.id = "licencia";
    caja("g-v-licencia", T("s_licencia", "Licencia"), lic);
    pintarLicencia(lic);
    const ver = document.createElement("div"); ver.className = "licencia version"; ver.id = "version";
    caja("g-v-version", T("s_version", "Versión"), ver);
    pintarVersion(ver);
    const repartir = () => {  // copias de las fichas que pinta movil.js, cada una en su recuadro
      const lis = [...ulPago.children];
      ulPermiso.replaceChildren(...lis.filter((li) => ["sin_permiso", "error"].includes(li.dataset.estado)).map((li) => li.cloneNode(true)));
      ulGratis.replaceChildren(...lis.filter((li) => li.dataset.estado === "sin_contador").map((li) => li.cloneNode(true)));
    };
    new MutationObserver(repartir).observe(ulPago, { childList: true });
    secG.remove();
  }

  // ---- Licencia (Pro): ver si está activo, suscribirse y pegar la clave de PayPal, sin comandos ----
  async function pintarLicencia(caja) {
    let d = null;
    try { const r = await fetch("licencia", { credentials: "same-origin", cache: "no-store" }); if (r.ok) d = await r.json(); } catch (e) { /* abajo */ }
    if (!d) { caja.closest("section").hidden = true; return; }  // sin licencia en este programa (o desde fuera)
    const lengua = document.documentElement.lang || "es";
    const dinero = (n) => { try { return new Intl.NumberFormat(lengua, { style: "currency", currency: d.precio.moneda || "USD", maximumFractionDigits: 0 }).format(n); } catch (e) { return `${n} ${d.precio.moneda || ""}`; } };
    const activo = (nota, dominio) => `<p class="lic-estado ok">${esc(T("lic_activo", "Pro activo"))}</p>`
      + `<p class="nota">${esc(nota)}</p><p class="lic-dominio">https://${esc(dominio)}</p>`;
    if (d.activo) { caja.innerHTML = activo(T("lic_activo_nota", "Tu móvil llega a este ordenador desde cualquier sitio por:"), d.dominio); return; }
    const precio = d.precio && d.precio.alta != null
      ? T("lic_precio", "{alta} al empezar y {mes} al mes. Cancelas cuando quieras.").replace("{alta}", dinero(d.precio.alta)).replace("{mes}", dinero(d.precio.mes)) : "";
    caja.innerHTML = `<p class="lic-estado">${esc(T("lic_gratis", "Versión gratis"))}</p>`
      + `<p class="nota">${esc(T("lic_gratis_nota", "Con el móvil en el wifi de casa funciona gratis. Con Pro llegas a este ordenador desde cualquier sitio, sin configurar nada."))}</p>`
      + (precio ? `<p class="lic-precio">${esc(precio)}</p>` : "")
      + (d.suscribirse ? `<p><a class="boton lic-suscribirse" href="${esc(d.suscribirse)}" target="_blank" rel="noopener">${esc(T("lic_suscribirse", "Suscribirme a Pro"))}</a></p>` : "")
      + `<p class="nota">${esc(T("lic_clave_ayuda", "Al pagar, PayPal te da un número que empieza por I-. Pégalo aquí:"))}</p>`
      + `<div class="lic-fila"><input id="lic-clave" autocomplete="off" spellcheck="false" placeholder="I-XXXXXXXXXXXX" aria-label="${esc(T("lic_clave", "Clave de Pro"))}">`
      + `<button class="boton" type="button" id="lic-activar">${esc(T("lic_activar", "Activar"))}</button></div>`
      + `<p class="nota" id="lic-aviso" role="status"></p>`;
    const boton = caja.querySelector("#lic-activar"), aviso = caja.querySelector("#lic-aviso"), entrada = caja.querySelector("#lic-clave");
    boton.onclick = async () => {
      const clave = entrada.value.trim();
      if (!clave) { aviso.textContent = T("lic_sin_clave", "Pega primero la clave que empieza por I-."); entrada.focus(); return; }
      boton.disabled = true; boton.textContent = T("lic_activando", "Activando…"); aviso.textContent = "";
      let r = null, j = {};
      try { r = await fetch("licencia/activar", { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ clave }) }); j = await r.json(); } catch (e) { /* abajo */ }
      if (r && r.ok) { caja.innerHTML = activo(T("lic_listo", "Listo. Cierra NexoControl y vuelve a abrirlo: después tu móvil entrará desde cualquier sitio por:"), j.dominio || ""); return; }
      boton.disabled = false; boton.textContent = T("lic_activar", "Activar");
      aviso.textContent = T("lic_error", "No se ha podido activar. Revisa que la clave empiece por I- y que haya internet.");
    };
    entrada.onkeydown = (e) => { if (e.key === "Enter") boton.click(); };
  }

  // ---- Versión: la que tiene y, si hay una nueva firmada, el botón para ponerla (Nexo se reinicia solo) ----
  async function pintarVersion(caja, mirar) {
    let d = null;
    try { const r = await fetch(`actualizacion${mirar ? "?mirar=1" : ""}`, { credentials: "same-origin", cache: "no-store" }); if (r.ok) d = await r.json(); } catch (e) { /* abajo */ }
    if (!d) { caja.closest("section").hidden = true; return; }
    const lengua = (document.documentElement.lang || "es").slice(0, 2);
    let html = `<p class="lic-estado">${esc(T("ver_tienes", "Tienes la {v}").replace("{v}", d.version))}</p>`;
    if (d.nueva) {
      const notas = (d.notas && (d.notas[lengua] || d.notas.en || d.notas.es)) || "";
      html += `<p class="lic-precio">${esc(T("ver_nueva", "Hay una versión nueva: la {v}").replace("{v}", d.nueva))}</p>`
        + (notas ? `<p class="nota">${esc(notas)}</p>` : "")
        + `<p><button class="boton" type="button" id="ver-instalar">${esc(T("ver_instalar", "Actualizar ahora"))}</button></p>`
        + `<p class="nota">${esc(T("ver_aviso", "Tarda un momento. Nexo se cierra y se vuelve a abrir solo; lo tuyo no se toca."))}</p>`;
    } else {
      html += `<p class="nota">${esc(T("ver_al_dia", "Está al día."))}</p>`
        + `<p><button class="boton" type="button" id="ver-mirar">${esc(T("ver_mirar", "Buscar actualizaciones"))}</button></p>`;
    }
    caja.innerHTML = html + `<p class="nota" id="ver-aviso" role="status"></p>`;
    try {  // datos anónimos al servidor de NexoControl: se pueden apagar aquí
      const r = await fetch("privacidad", { credentials: "same-origin", cache: "no-store" });
      if (r.ok) {
        const p = await r.json();
        const fila = document.createElement("label"); fila.className = "ver-privacidad";
        const c = document.createElement("input"); c.type = "checkbox"; c.id = "ver-anonimos"; c.checked = !!p.datos_anonimos;
        const s = document.createElement("span"); s.textContent = T("ver_anonimos", "Mandar datos anónimos para mejorar NexoControl (nunca tus archivos, conversaciones ni claves)");
        fila.append(c, s);
        c.onchange = async () => {
          c.disabled = true;
          try { await fetch("privacidad", { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ datos_anonimos: c.checked }) }); } catch (e) { c.checked = !c.checked; }
          c.disabled = false;
        };
        caja.append(fila);
      }
    } catch (e) { /* sin el interruptor */ }
    const aviso = caja.querySelector("#ver-aviso");
    const mirarB = caja.querySelector("#ver-mirar");
    if (mirarB) mirarB.onclick = () => { mirarB.disabled = true; pintarVersion(caja, true); };
    const instalarB = caja.querySelector("#ver-instalar");
    if (instalarB) instalarB.onclick = async () => {
      instalarB.disabled = true; instalarB.textContent = T("ver_instalando", "Actualizando…");
      let r = null;
      try { r = await fetch("actualizacion/instalar", { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" }, body: "{}" }); } catch (e) { /* abajo */ }
      if (r && r.ok) {
        aviso.textContent = T("ver_hecho", "Hecho. Nexo se está reiniciando: esta pantalla vuelve sola en unos segundos.");
        setTimeout(() => location.reload(), 15000);
        return;
      }
      instalarB.disabled = false; instalarB.textContent = T("ver_instalar", "Actualizar ahora");
      aviso.textContent = T("ver_error", "No se ha podido actualizar y todo sigue como estaba. Prueba más tarde.");
    };
  }

  // ---- los recuadros de cada pestaña del móvil (sin chats ni Pantalla) ----
  const ventanas = [centro];
  for (const s of [...movil.children]) {
    if (s.tagName !== "SECTION" || s.matches(".solo-pantalla")) continue;
    if (s.matches('[aria-labelledby="t-ia-res"], [aria-labelledby="t-codigo"], .codigo')) continue;  // nada de chats en el PC
    const solo = [...s.classList].find((c) => c.startsWith("solo-"));
    if (!solo) continue;
    s.classList.remove(solo);
    s.classList.add("ventana");
    s.dataset.grupo = solo.slice(5);
    s.dataset.id = s.id || s.getAttribute("aria-labelledby") || s.getAttribute("aria-label") || `${solo}-${ventanas.length}`;
    ventanas.push(s);
  }
  const bVolverPc = $("b-volver-pc"); if (bVolverPc) bVolverPc.hidden = true;  // la lista ya está al lado

  // ---- utilidades nuevas (datos de /utilidades/datos) ----
  let datos = null;
  const historial = { cpu: [], red_b: [], red_s: [], gpu: [] };
  const UTILS = [
    { k: "reloj", t: T("u_reloj", "Reloj"), pintar: pintarReloj },
    { k: "tiempo", t: T("u_tiempo", "El tiempo"), pintar: pintarTiempo },
    { k: "velocidad", t: T("u_velocidad", "Velocidad de internet"), pintar: pintarVelocidad },
    { k: "grafica", t: T("u_grafica", "Tarjeta gráfica"), pintar: pintarGrafica },
    { k: "nucleos", t: T("u_nucleos", "Procesador por núcleos"), pintar: pintarNucleos },
    { k: "procesos", t: T("u_procesos", "Lo que más gasta"), pintar: pintarProcesos },
    { k: "discos", t: T("u_discos", "Discos"), pintar: pintarDiscos },
    { k: "red", t: T("u_red", "Red en directo"), pintar: pintarRed },
    { k: "aparatos", t: T("u_aparatos", "Aparatos en la red"), pintar: pintarAparatos },
    { k: "encendido", t: T("u_encendido", "Tiempo encendido"), pintar: pintarEncendido },
    { k: "agenda", t: T("u_agenda", "Alarmas y recordatorios"), pintar: pintarAgenda },
    { k: "listas", t: T("u_listas", "Listas"), pintar: pintarListas },
    { k: "bateria", t: T("u_bateria", "Batería"), pintar: pintarBateria, si: (d) => d && d.bateria },
    { k: "temperaturas", t: T("u_temperaturas", "Temperaturas"), pintar: pintarTemperaturas, fuente: "estado" },
    { k: "memoria", t: T("u_memoria", "Memoria RAM"), pintar: pintarMemoria, fuente: "estado" },
    { k: "procesador", t: T("u_procesador", "Uso del procesador"), pintar: pintarProcesador, fuente: "estado" },
    { k: "salud", t: T("u_salud", "Salud de los discos"), pintar: pintarSalud, fuente: "estado" },
    { k: "ram_procesos", t: T("u_ram_procesos", "Lo que más memoria usa"), pintar: pintarRamProcesos, fuente: "estado" },
    { k: "avisos", t: T("u_avisos", "Avisos del ordenador"), pintar: pintarAvisos, fuente: "estado" },
    { k: "claude_ahora", t: T("u_claude_ahora", "Qué hace Claude ahora"), pintar: pintarClaudeAhora, fuente: "estado" },
    { k: "conversacion", t: T("u_conversacion", "Lo último que has dicho a Nexo"), pintar: pintarConversacion, fuente: "estado" },
    { k: "gasto_ia", t: T("u_gasto_ia", "Gasto en las IA"), pintar: pintarGastoIA, fuente: "gastos+ia" },
    { k: "ias", t: T("u_ias", "Todas las IA"), pintar: pintarIAs, fuente: "gastos+ia" },
    { k: "saldos", t: T("u_saldos", "Saldos de los servicios"), pintar: pintarSaldos, fuente: "gastos" },
    { k: "fijos", t: T("u_fijos", "Gastos fijos"), pintar: pintarFijos, fuente: "gastos" },
    { k: "ia_ultimo", t: T("u_ia_ultimo", "Lo último que ha creado la IA"), pintar: pintarIAUltimo, fuente: "ia" },
    { k: "calendario", t: T("u_calendario", "Calendario"), pintar: pintarCalendario, fuente: "" },
  ];
  // de dónde sale cada cosa y cada cuánto se pide (ms); «datos» es /utilidades/datos
  const F = {};  // estado, gastos, ia: lo último que ha llegado
  const FUENTES = { estado: ["estado", 3000], gastos: ["gastos", 60000], ia: ["ia/historial", 30000], oficina: ["oficina", 10000] };
  const fuentesDe = (u) => (u.fuente === undefined ? ["datos"] : u.fuente ? u.fuente.split("+") : []);
  const listo = (u) => u.k === "reloj" || fuentesDe(u).every((f) => (f === "datos" ? !!datos : !!F[f]));
  let puestas = leer(CLAVE_UTILS, []);
  let quitados = leer(CLAVE_QUITADOS, []);
  // recuadros puestos en una pestaña que no es la suya (y todas las utilidades): { vista: [ids] }
  const CLAVE_EN = "nexo-pc-en";
  let en = leer(CLAVE_EN, null);
  if (!en || typeof en !== "object" || Array.isArray(en)) {  // de antes: los extras y las utilidades iban solo en Nexo
    en = { vscode: [...new Set([...leer(CLAVE_EXTRAS, []),
      ...puestas.filter((k) => !quitados.includes(`util-${k}`)).map((k) => `util-${k}`)])] };
    escribir(CLAVE_EN, en);
  }
  const enDe = (vk) => (en[vk] = en[vk] || []);
  const NOMBRE_VISTA = { vscode: "Nexo", ia: "IA", ordenadores: "Ordenadores", gastos: "Servicios" };
  const nombreVista = (vk) => T(`g_${vk}`, NOMBRE_VISTA[vk] || vk);
  // poner un recuadro en una pestaña: abajo del todo, sin descolocar lo que ya hay
  function ponerEn(vk, id) {
    const u = id.startsWith("util-") && UTILS.find((x) => `util-${x.k}` === id);
    if (u) { ventanaUtil(u); if (!puestas.includes(u.k)) { puestas.push(u.k); escribir(CLAVE_UTILS, puestas); } }
    const v = ventanas.find((x) => x.dataset.id === id);
    if (!v) return false;
    const suya = (VISTAS[vk] || { grupos: [] }).grupos.includes(v.dataset.grupo);
    if (suya) { quitados = quitados.filter((x) => x !== id); escribir(CLAVE_QUITADOS, quitados); }
    else if (!enDe(vk).includes(id)) { enDe(vk).push(id); escribir(CLAVE_EN, en); }
    const L = todo[vk];
    if (L && !L[id]) {
      const fondo = Object.values(L).reduce((m, l) => Math.max(m, (l.y || 0) + (l.h || 0)), 0);
      L[id] = { x: 0, w: Math.min(0.3, Math.max(240 / Math.max(ancho(), 1), 0.2)), y: snap(fondo + HUECO), h: 320, z: ++arriba };
      guardar();
    }
    return true;
  }
  const dondeEsta = (id) => Object.keys(en).filter((vk) => en[vk].includes(id)).map(nombreVista);
  // las fichas del catálogo se arrastran hasta un icono del menú de abajo
  function arrastrable(el, id) {
    el.draggable = true; el.dataset.recuadro = id;
    el.title = T("cat_arrastra_t", "Arrastra hasta una pestaña del menú de abajo para ponerlo allí");
    el.addEventListener("dragstart", (e) => {
      e.dataTransfer.setData("text/nexo-recuadro", id); e.dataTransfer.effectAllowed = "copy";
      muelle.classList.add("recibe"); el.classList.add("arrastrando");
    });
    el.addEventListener("dragend", () => { muelle.classList.remove("recibe"); el.classList.remove("arrastrando"); });
  }
  const utilVentanas = {};
  function ventanaUtil(u) {
    if (utilVentanas[u.k]) return utilVentanas[u.k];
    const s = document.createElement("section");
    s.className = "ventana util"; s.dataset.grupo = "util"; s.dataset.id = `util-${u.k}`; s.dataset.util = u.k;
    s.innerHTML = `<h2>${esc(u.t)}</h2><div class="util-cuerpo">${SIN(T("cargando", "Cargando…"))}</div>`;
    utilVentanas[u.k] = s; ventanas.push(s); lienzo.appendChild(s); ponerX(s);
    return s;
  }

  // ---- el catálogo (pestaña Utilidades) ----
  const catalogo = document.createElement("section");
  catalogo.className = "ventana catalogo"; catalogo.dataset.grupo = "catalogo"; catalogo.dataset.id = "catalogo";
  catalogo.innerHTML = `<h2>${esc(T("utilidades", "Utilidades"))}</h2>`
    + `<p class="nota">${esc(T("cat_nota2", "Toca «Añadir» o arrastra una ficha hasta una pestaña del menú de abajo para ponerla allí. Lo que quites con la × vuelve aquí."))}</p>`
    + `<h3 class="cat-titulo" id="cat-t-pestanas">${esc(T("cat_pestanas", "Pestañas quitadas"))}</h3><div class="cat-rejilla" id="cat-pestanas"></div>`
    + `<h3 class="cat-titulo" id="cat-t-quitados">${esc(T("cat_quitados", "Quitados de la pantalla"))}</h3><div class="cat-rejilla" id="cat-quitados"></div>`
    + `<h3 class="cat-titulo">${esc(T("cat_nuevas", "Utilidades"))}</h3><div class="cat-rejilla" id="cat-utils"></div>`
    + `<h3 class="cat-titulo">${esc(T("cat_otras", "Recuadros de todas las pestañas"))}</h3><div class="cat-rejilla" id="cat-otras"></div>`;
  ventanas.push(catalogo);

  function pintarCatalogo() {
    const q = $("cat-quitados");
    const lista = quitados.map((id) => ventanas.find((v) => v.dataset.id === id)).filter(Boolean);
    $("cat-t-quitados").hidden = q.hidden = !lista.length;
    q.innerHTML = "";
    for (const v of lista) {
      const h = v.querySelector("h2");
      const el = document.createElement("div"); el.className = "cat-ficha";
      el.innerHTML = `<b>${esc(h ? h.textContent : v.getAttribute("aria-label") || v.dataset.id)}</b>`
        + `<span class="nota">${esc(T("cat_en", "En"))} ${esc(T(`g_${v.dataset.grupo}`, NOMBRE_GRUPO[v.dataset.grupo] || ""))}</span>`
        + `<button class="boton" type="button">${esc(T("cat_poner", "Volver a poner"))}</button>`;
      el.querySelector("button").onclick = () => { quitados = quitados.filter((x) => x !== v.dataset.id); escribir(CLAVE_QUITADOS, quitados); pintarCatalogo(); };
      arrastrable(el, v.dataset.id);
      q.appendChild(el);
    }
    const u = $("cat-utils");
    u.innerHTML = "";
    for (const x of UTILS) {
      if (x.si && !x.si(datos)) continue;
      const puesta = enDe("vscode").includes(`util-${x.k}`), donde = dondeEsta(`util-${x.k}`);
      const el = document.createElement("div"); el.className = "cat-ficha"; el.dataset.util = x.k;
      el.innerHTML = `<b>${esc(x.t)}</b><div class="util-cuerpo">${SIN(T("cargando", "Cargando…"))}</div>`
        + (donde.length ? `<span class="nota cat-donde">${esc(T("cat_esta_en", "Está en"))} ${esc(donde.join(", "))}</span>` : "")
        + `<button class="boton" type="button" ${puesta ? "disabled" : ""}>${esc(puesta ? T("cat_puesta", "Ya está en Nexo") : T("cat_anadir", "Añadir a Nexo"))}</button>`;
      el.querySelector("button").onclick = () => anadirUtil(x);
      arrastrable(el, `util-${x.k}`);
      u.appendChild(el);
      if (listo(x)) x.pintar(el.querySelector(".util-cuerpo"), datos);
    }
    // todos los recuadros de las pestañas (Nexo, IA, Ordenadores, Servicios): también se pueden poner en la de Nexo
    const o = $("cat-otras");
    o.innerHTML = "";
    for (const v of ventanas) {
      if (!["vscode", "ia", "ordenadores", "nexo", "gastos"].includes(v.dataset.grupo) || quitados.includes(v.dataset.id)) continue;
      const h = v.querySelector("h2");
      const puesto = v.dataset.grupo === "vscode" || enDe("vscode").includes(v.dataset.id);
      const el = document.createElement("div"); el.className = "cat-ficha cat-otra";
      el.innerHTML = `<b>${esc(h ? h.textContent : v.getAttribute("aria-label") || v.dataset.id)}</b>`
        + `<span class="nota">${esc(T("cat_en", "En"))} ${esc(T(`g_${v.dataset.grupo}`, NOMBRE_GRUPO[v.dataset.grupo] || ""))}</span>`
        + `<button class="boton" type="button" ${puesto ? "disabled" : ""}>${esc(puesto ? T("cat_puesta", "Ya está en Nexo") : T("cat_anadir", "Añadir a Nexo"))}</button>`;
      el.querySelector("button").onclick = () => { ponerEn("vscode", v.dataset.id); pintarCatalogo(); };
      arrastrable(el, v.dataset.id);
      o.appendChild(el);
    }
    // pestañas quitadas del menú: se vuelven a poner desde aquí
    const pq = $("cat-pestanas"), sin = pestQuitadas.filter((vk) => muelle.querySelector(`.icono[data-vista="${vk}"]`));
    $("cat-t-pestanas").hidden = pq.hidden = !sin.length;
    pq.innerHTML = "";
    for (const vk of sin) {
      const el = document.createElement("div"); el.className = "cat-ficha";
      el.innerHTML = `<b>${esc(nombreVista(vk))}</b><button class="boton" type="button">${esc(T("cat_poner", "Volver a poner"))}</button>`;
      el.querySelector("button").onclick = () => { pestQuitadas = pestQuitadas.filter((x) => x !== vk); escribir(CLAVE_SIN, pestQuitadas); ordenarMuelle(); pintarCatalogo(); };
      pq.appendChild(el);
    }
  }
  function anadirUtil(u) {
    ponerEn("vscode", `util-${u.k}`);
    pintarCatalogo(); refrescarUtils();
  }

  // ---- la × de cada recuadro: lo quita de la pantalla y lo deja en Utilidades ----
  function ponerX(v) {
    if (v === centro || v === catalogo || v.querySelector(":scope > .quitar")) return;
    const b = document.createElement("button");
    b.type = "button"; b.className = "quitar"; b.textContent = "×";
    b.title = T("quitar_t", "Quitar de la pantalla (queda en Utilidades)");
    b.setAttribute("aria-label", b.title);
    b.onclick = (e) => {
      e.stopPropagation();
      if (enDe(vistaActual).includes(v.dataset.id)) {  // puesto aquí desde Utilidades: sale de esta pestaña y sigue en las demás
        en[vistaActual] = enDe(vistaActual).filter((x) => x !== v.dataset.id); escribir(CLAVE_EN, en);
      } else if (!quitados.includes(v.dataset.id)) { quitados.push(v.dataset.id); escribir(CLAVE_QUITADOS, quitados); }
      mostrar();
    };
    v.appendChild(b);
  }
  for (const v of ventanas) { lienzo.appendChild(v); ponerX(v); }
  {  // al abrir, cada pestaña con plano lleva exactamente sus recuadros (aunque se hubieran quitado con la ×)
    let cambia = false;
    for (const [vk, plano] of Object.entries(PLANOS)) {
      for (const [id] of plano.flatMap((col) => col.c)) {
        if (id === "centro") continue;
        if (quitados.includes(id)) { quitados = quitados.filter((x) => x !== id); cambia = true; }
        const u = id.startsWith("util-") && UTILS.find((x) => `util-${x.k}` === id);
        if (u && !puestas.includes(u.k)) { puestas.push(u.k); cambia = true; }
        const v = ventanas.find((x) => x.dataset.id === id);
        const suya = v && VISTAS[vk].grupos.includes(v.dataset.grupo);
        if ((u || (v && !suya)) && !enDe(vk).includes(id)) { enDe(vk).push(id); cambia = true; }
      }
    }
    if (cambia) { escribir(CLAVE_QUITADOS, quitados); escribir(CLAVE_UTILS, puestas); escribir(CLAVE_EN, en); }
  }
  for (const k of puestas) { const u = UTILS.find((x) => x.k === k); if (u) ventanaUtil(u); }
  for (const id of Object.values(en).flat()) {  // utilidades puestas en alguna pestaña aunque no estén en la lista
    const u = id.startsWith("util-") && UTILS.find((x) => `util-${x.k}` === id); if (u) ventanaUtil(u);
  }

  // ---- colocar: cada pestaña con su colocación; x y ancho en fracción del lienzo, alto en píxeles ----
  let todo = leer(CLAVE, {});
  if (typeof todo !== "object" || Array.isArray(todo)) todo = {};
  let arriba = 1, vistaActual = "vscode";
  const ancho = () => lienzo.clientWidth;
  const snap = (n) => Math.round(n / REJILLA) * REJILLA;
  const lugaresDe = (vk) => (todo[vk] = todo[vk] || {});
  const guardar = () => escribir(CLAVE, todo);
  const visibles = (vk) => {
    const cfg = VISTAS[vk];
    return ventanas.filter((v) => (v === centro ? !!cfg.centro
      : (cfg.grupos.includes(v.dataset.grupo) && !quitados.includes(v.dataset.id)) || (vk !== "utilidades" && enDe(vk).includes(v.dataset.id))));
  };

  // alto que queda libre entre el principio del lienzo y el menú de abajo
  function altoLibre() {
    const arriba0 = lienzo.getBoundingClientRect().top + scrollY;
    const m = muelle.getBoundingClientRect();
    const pie = m.height ? Math.min(Math.max(innerHeight - m.top, 0), 150) : 96;
    return Math.max(Math.floor(innerHeight - arriba0 - pie - HUECO), 420);
  }
  // columnas que llenan el ancho y recuadros que llenan el alto, con el mismo hueco entre todos
  function porPlano(plano, lista, W, alto) {
    const r = {}, hay = new Set(lista.map((v) => v.dataset.id));
    const cols = plano.map((col) => ({ w: col.w, c: col.c.filter(([id]) => hay.has(id)) })).filter((col) => col.c.length);
    const sw = cols.reduce((a, col) => a + col.w, 0), libre = W - HUECO * (cols.length - 1);
    let x = 0;
    cols.forEach((col, i) => {
      const w = i === cols.length - 1 ? W - x : Math.round((libre * col.w) / sw);
      const sp = col.c.reduce((a, [, p]) => a + p, 0), alt = alto - HUECO * (col.c.length - 1);
      let y = 0;
      col.c.forEach(([id, p], j) => {
        const h = j === col.c.length - 1 ? alto - y : Math.round((alt * p) / sp);
        r[id] = { x: x / W, w: w / W, y, h, z: 1 };
        y += h + HUECO;
      });
      x += w + HUECO;
    });
    const resto = lista.filter((v) => !r[v.dataset.id]);  // lo añadido aparte: debajo, en tres columnas
    const wr = (W - 2 * HUECO) / 3;
    resto.forEach((v, i) => { r[v.dataset.id] = { x: ((i % 3) * (wr + HUECO)) / W, w: wr / W, y: alto + HUECO + Math.floor(i / 3) * (320 + HUECO), h: 320, z: 1 }; });
    return r;
  }
  function porDefecto(vk, lista) {
    const W = ancho();
    const alto = altoLibre();
    const r = {};
    const conCentro = lista.includes(centro);
    const otras = lista.filter((v) => v !== centro);
    if (PLANOS[vk]) return porPlano(PLANOS[vk], lista, W, alto);
    if (vk === "ordenadores") {  // una columna por ordenador, con sus recuadros uno debajo de otro; «Añadir» estrecho
      const pcs = otras.filter((x) => x.dataset.grupo === "equipos");
      const plano = [];
      if (pcs.length <= 3) pcs.forEach((v) => plano.push({ w: Number(v.dataset.ancho) || 1, c: [[v.dataset.id, 1]] }));
      else for (let i = 0; i < pcs.length; i += 2) plano.push({ w: 1, c: pcs.slice(i, i + 2).map((v) => [v.dataset.id, 1]) });
      const add = otras.find((v) => v.dataset.grupo === "anadir");
      if (add) plano.push({ w: 0.34, c: [[add.dataset.id, 1]] });
      return porPlano(plano, lista, W, alto);
    }
    if (!conCentro && otras.length === 1) {  // Servicios y Utilidades: un recuadro que ocupa todo
      r[otras[0].dataset.id] = { x: 0, w: 1, y: 0, h: snap(alto), z: 1 };
      return r;
    }
    let xs, lado, cols;
    if (conCentro) {
      const dos = otras.length > 2;  // con pocos recuadros, una columna a cada lado
      const nl = dos ? 4 : 2;
      lado = (W - nl * HUECO) * (dos ? 0.2 : 0.27);
      const medio = W - nl * lado - nl * HUECO;
      xs = dos ? [0, lado + HUECO, 2 * lado + 2 * HUECO + medio, 3 * lado + 3 * HUECO + medio] : [0, lado + medio + 2 * HUECO];
      const izq = dos ? 2 * lado + 2 * HUECO : lado + HUECO;
      r.centro = { x: izq / W, w: medio / W, y: 0, h: alto, z: 1 };
      cols = xs.map(() => []);
      const orden = dos ? [0, 3, 1, 2] : [0, 1];
      otras.forEach((v, i) => cols[orden[i % orden.length]].push(v));
    } else {
      const n = Math.min(Math.max(otras.length, 1), 3);
      lado = (W - (n - 1) * HUECO) / n;
      xs = Array.from({ length: n }, (_, i) => i * (lado + HUECO));
      cols = xs.map(() => []);
      otras.forEach((v, i) => cols[i % n].push(v));
    }
    cols.forEach((col, c) => {
      const h = (alto - HUECO * (col.length - 1)) / Math.max(col.length, 1);
      col.forEach((v, j) => { r[v.dataset.id] = { x: xs[c] / W, w: lado / W, y: snap(j * (h + HUECO)), h: snap(h), z: 1 }; });
    });
    return r;
  }
  function aplicar() {
    const W = ancho(), L = lugaresDe(vistaActual), lista = visibles(vistaActual);
    let fondo = 0;
    for (const v of ventanas) {
      const l = L[v.dataset.id];
      const ve = lista.includes(v) && l;
      v.style.display = ve ? "" : "none";
      if (!ve) continue;
      v.style.left = `${l.x * W}px`; v.style.top = `${l.y}px`;
      v.style.width = `${l.w * W}px`; v.style.height = `${l.h}px`;
      if (v === centro) v.style.setProperty("--nucleo", `${Math.round(Math.max(110, Math.min(l.w * W - 24, l.h - 250, 560)))}px`);
      v.style.zIndex = l.z || 1;
      arriba = Math.max(arriba, l.z || 1);
      fondo = Math.max(fondo, l.y + l.h);
    }
    lienzo.style.height = `${fondo + 40}px`;
  }
  const deFabrica = new Set(["vscode", "ia", "ordenadores", "gastos"]);  // aún no se han colocado desde que se abrió
  const tocado = {};  // pestañas en las que has movido o estirado algo desde que se abrió
  function colocar(recolocar) {
    if (deFabrica.has(vistaActual)) { deFabrica.delete(vistaActual); recolocar = true; }
    if (recolocar) tocado[vistaActual] = false;
    const lista = visibles(vistaActual), L = lugaresDe(vistaActual);
    if (recolocar || lista.some((v) => !L[v.dataset.id])) {
      const d = porDefecto(vistaActual, lista);
      todo[vistaActual] = recolocar ? d : Object.assign(d, L);
      guardar();
    }
    aplicar();
  }
  function mostrar() {
    vistaActual = claveVista(document.body.dataset.vista || "vscode");
    const cfg = VISTAS[vistaActual];
    for (const [g, m] of Object.entries(minis)) m.style.display = g === cfg.centro ? "" : "none";
    if (vistaActual === "utilidades") pintarCatalogo();
    if (vistaActual === "ordenadores") pintarEquipos();
    colocar(false);
    refrescarUtils();
    if (hayUtilsAVista() && !datos) pedirDatos();
  }
  new MutationObserver(mostrar).observe(document.body, { attributes: true, attributeFilter: ["data-vista"] });

  // ---- mover y cambiar de tamaño ----
  function arrastrar(v, ev, modo) {
    ev.preventDefault();
    const l = lugaresDe(vistaActual)[v.dataset.id], W = ancho();
    if (!l) return;
    const ini = { x: ev.clientX, y: ev.clientY, px: l.x * W, py: l.y, pw: l.w * W, ph: l.h };
    l.z = ++arriba; v.style.zIndex = l.z;
    v.classList.add(modo === "mover" ? "moviendo" : "estirando");
    const mover = (e) => {
      const dx = e.clientX - ini.x, dy = e.clientY - ini.y;
      if (modo === "mover") {
        l.x = Math.min(Math.max(snap(ini.px + dx), 0), W - ini.pw) / W;
        l.y = Math.max(snap(ini.py + dy), 0);
      } else {
        l.w = Math.min(Math.max(snap(ini.pw + dx), 220), W - l.x * W) / W;
        l.h = Math.max(snap(ini.ph + dy), 100);
      }
      aplicar();
    };
    const soltar = () => {
      removeEventListener("pointermove", mover); removeEventListener("pointerup", soltar);
      v.classList.remove("moviendo", "estirando");
      tocado[vistaActual] = true;
      guardar();
    };
    addEventListener("pointermove", mover); addEventListener("pointerup", soltar);
  }
  lienzo.addEventListener("pointermove", (e) => {  // el cursor dice qué se puede hacer
    const v = e.target.closest(".ventana");
    if (!v || v.classList.contains("moviendo") || v.classList.contains("estirando")) return;
    const r = v.getBoundingClientRect();
    v.style.cursor = (r.right - e.clientX < 22 && r.bottom - e.clientY < 22) ? "nwse-resize" : (e.clientY - r.top < 20 ? "grab" : "");
  });
  lienzo.addEventListener("pointerdown", (e) => {
    const v = e.target.closest(".ventana");
    if (!v || e.button !== 0 || e.target.closest(".quitar, button, a, input, select, textarea")) return;
    const r = v.getBoundingClientRect();
    if (r.right - e.clientX < 22 && r.bottom - e.clientY < 22) return arrastrar(v, e, "estirar");  // la esquina
    if (e.clientY - r.top < 20 || e.target.closest(".ventana > h2")) return arrastrar(v, e, "mover");  // la franja de arriba
    const l = lugaresDe(vistaActual)[v.dataset.id];  // tocar un recuadro lo trae delante
    if (l && (l.z || 1) < arriba) { l.z = ++arriba; v.style.zIndex = l.z; guardar(); }
  });

  // ---- el menú de abajo también se mueve: agarradera ⋮⋮ (doble clic: vuelve a su sitio) ----
  const CLAVE_MUELLE = "nexo-pc-muelle";
  const asa = document.createElement("span");
  asa.className = "asa-muelle"; asa.textContent = "⋮⋮"; asa.title = T("muelle_t", "Arrastra para mover el menú (doble clic: a su sitio)");
  muelle.prepend(asa);
  function ponerMuelle(p) {
    if (!p) { muelle.style.left = ""; muelle.style.bottom = ""; return; }
    muelle.style.left = `${Math.min(Math.max(p.x, 0.05), 0.95) * innerWidth}px`;
    muelle.style.bottom = `${Math.min(Math.max(p.b, 0), innerHeight - 60)}px`;
  }
  ponerMuelle(leer(CLAVE_MUELLE, null));
  asa.addEventListener("dblclick", () => { escribir(CLAVE_MUELLE, null); ponerMuelle(null); });
  asa.addEventListener("pointerdown", (ev) => {
    ev.preventDefault();
    const r = muelle.getBoundingClientRect();
    const ini = { x: ev.clientX, y: ev.clientY, cx: r.left + r.width / 2, b: innerHeight - r.bottom };
    muelle.classList.add("moviendo");
    const mover = (e) => {
      const p = { x: (ini.cx + e.clientX - ini.x) / innerWidth, b: ini.b - (e.clientY - ini.y) };
      ponerMuelle(p); muelle._p = p;
    };
    const soltar = () => {
      removeEventListener("pointermove", mover); removeEventListener("pointerup", soltar);
      muelle.classList.remove("moviendo");
      if (muelle._p) escribir(CLAVE_MUELLE, muelle._p);
    };
    addEventListener("pointermove", mover); addEventListener("pointerup", soltar);
  });
  addEventListener("resize", () => ponerMuelle(leer(CLAVE_MUELLE, null)));

  // ---- pestañas del menú: se mueven arrastrándolas, se quitan con su × y reciben recuadros de Utilidades ----
  const CLAVE_ORDEN = "nexo-pc-orden-pestanas", CLAVE_SIN = "nexo-pc-pestanas-quitadas";
  let pestQuitadas = leer(CLAVE_SIN, []);
  const iconos = () => [...muelle.querySelectorAll(".icono")];
  function ordenarMuelle() {
    for (const vk of leer(CLAVE_ORDEN, [])) { const b = muelle.querySelector(`.icono[data-vista="${vk}"]`); if (b) muelle.appendChild(b); }
    for (const b of iconos()) b.hidden = b.dataset.vista !== "utilidades" && pestQuitadas.includes(b.dataset.vista);
    const actual = muelle.querySelector('.icono[aria-pressed="true"]');
    if (actual && actual.hidden) (iconos().find((b) => !b.hidden) || bUtil).click();  // la que se veía ya no está
  }
  function avisoEn(b, texto) {
    const a = document.createElement("span"); a.className = "aviso-muelle"; a.textContent = texto; a.setAttribute("role", "status");
    b.appendChild(a); setTimeout(() => a.remove(), 1600);
  }
  for (const b of iconos()) {
    const vk = b.dataset.vista;
    b.draggable = true;
    if (vk !== "utilidades") {
      const x = document.createElement("span");
      x.className = "quitar-pestana"; x.textContent = "×"; x.setAttribute("role", "button");
      x.title = T("pestana_quitar_t", "Quitar esta pestaña del menú (vuelve desde Utilidades)"); x.setAttribute("aria-label", x.title);
      x.addEventListener("click", (e) => {
        e.stopPropagation(); e.preventDefault();
        if (!pestQuitadas.includes(vk)) pestQuitadas.push(vk);
        escribir(CLAVE_SIN, pestQuitadas); ordenarMuelle(); if (vistaActual === "utilidades") pintarCatalogo();
      });
      b.appendChild(x);
    }
    b.addEventListener("dragstart", (e) => {
      if (e.target !== b) return;
      e.dataTransfer.setData("text/nexo-pestana", vk); e.dataTransfer.effectAllowed = "move"; b.classList.add("arrastrando");
    });
    b.addEventListener("dragend", () => { b.classList.remove("arrastrando"); iconos().forEach((i) => i.classList.remove("soltar")); });
    b.addEventListener("dragover", (e) => {
      const tipos = [...e.dataTransfer.types];
      const recuadro = tipos.includes("text/nexo-recuadro") && vk !== "utilidades";
      if (!recuadro && !tipos.includes("text/nexo-pestana")) return;
      e.preventDefault(); e.dataTransfer.dropEffect = recuadro ? "copy" : "move"; b.classList.add("soltar");
    });
    b.addEventListener("dragleave", () => b.classList.remove("soltar"));
    b.addEventListener("drop", (e) => {
      e.preventDefault(); b.classList.remove("soltar");
      const id = e.dataTransfer.getData("text/nexo-recuadro");
      if (id) {
        if (vk === "utilidades" || !ponerEn(claveVista(vk), id)) return;
        avisoEn(b, T("puesto", "Puesto"));
        if (vistaActual === "utilidades") pintarCatalogo(); else mostrar();
        refrescarUtils();
        return;
      }
      const otra = e.dataTransfer.getData("text/nexo-pestana");
      const mueve = otra && muelle.querySelector(`.icono[data-vista="${otra}"]`);
      if (!mueve || mueve === b) return;
      const r = b.getBoundingClientRect();
      muelle.insertBefore(mueve, e.clientX > r.left + r.width / 2 ? b.nextSibling : b);
      escribir(CLAVE_ORDEN, iconos().map((i) => i.dataset.vista));
    });
  }
  ordenarMuelle();

  // ---- botón para volver a la colocación de fábrica (de la pestaña que se ve) ----
  const recolocar = document.createElement("button");
  recolocar.type = "button"; recolocar.className = "boton recolocar"; recolocar.textContent = T("recolocar", "Recolocar");
  recolocar.title = T("recolocar_t", "Volver a colocar los recuadros como al principio");
  recolocar.onclick = () => colocar(true);
  const esquina = document.createElement("div");  // la cabecera no sale en el PC: los botones van en la esquina
  esquina.className = "pc-esquina";
  document.body.appendChild(esquina);

  // ---- «Vincular móvil»: los pasos y el código para escanear (también se abre sola si llega con #vincular) ----
  const TQ = (k, es) => {  // textos comunes (qr.*) de textos.js
    try { const t = window.textos && window.textos.tr && window.textos.tr(k); if (t && t !== k) return t; } catch (e) { /* nada */ }
    return es;
  };
  const vincular = document.createElement("button");
  vincular.type = "button"; vincular.className = "boton recolocar vincular"; vincular.textContent = T("vincular", "Vincular móvil");
  vincular.onclick = () => abrirVincular();
  esquina.append(vincular, recolocar);
  const hojaV = document.createElement("div");
  hojaV.className = "hoja hoja-vincular"; hojaV.id = "hoja-vincular"; hojaV.hidden = true;
  hojaV.setAttribute("role", "dialog"); hojaV.setAttribute("aria-labelledby", "t-vincular");
  document.body.appendChild(hojaV);
  hojaV.addEventListener("click", (e) => { if (e.target === hojaV) hojaV.hidden = true; });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") hojaV.hidden = true; });
  async function abrirVincular() {
    const caja = document.createElement("div");
    caja.className = "hoja-caja";
    const h = document.createElement("h2"); h.id = "t-vincular"; h.textContent = TQ("qr.titulo", "Vincular el móvil");
    const pasos = document.createElement("p"); pasos.className = "v-pasos";
    pasos.textContent = T("vincular_pasos", "Así se enlaza: abre la cámara del móvil, apunta a este código y toca el enlace que aparece. Nexo se abrirá en tu móvil y quedará enlazado.");
    const cuerpo = document.createElement("div"); cuerpo.className = "v-cuerpo"; cuerpo.setAttribute("role", "status");
    const cerrar = document.createElement("button"); cerrar.type = "button"; cerrar.className = "boton"; cerrar.id = "v-cerrar";
    cerrar.textContent = T("cerrar", "Cerrar"); cerrar.onclick = () => { hojaV.hidden = true; };
    const botones = document.createElement("div"); botones.className = "hoja-botones"; botones.append(cerrar);
    caja.append(h, pasos, cuerpo, botones);
    hojaV.replaceChildren(caja);
    hojaV.hidden = false;
    let d = null;
    try { const r = await fetch("vincular-movil", { credentials: "same-origin" }); if (r.ok) d = await r.json(); } catch (e) { /* abajo */ }
    if (!d || d.sin_config) {
      pasos.textContent = T("vincular_sin", "El móvil se enlaza en cuanto tu plan de NexoControl está activo. Cuando lo esté, pulsa aquí «Vincular móvil».");
      return;
    }
    const qr = document.createElement("div"); qr.className = "v-qr";
    qr.innerHTML = d.svg;  // lo genera Nexo en este ordenador (qrcode), no viene de fuera
    const otra = document.createElement("p"); otra.className = "hoja-estado";
    otra.append(TQ("qr.abre", "En el móvil abre esta dirección:") + " ");
    const dir = document.createElement("b"); dir.textContent = d.direccion; otra.append(dir);
    if (d.codigo) {
      otra.append(" " + TQ("qr.numero", "y escribe este número (sirve una vez y caduca en 10 minutos):") + " ");
      const cod = document.createElement("b"); cod.className = "v-codigo"; cod.textContent = d.codigo; otra.append(cod);
    }
    const aviso = document.createElement("p"); aviso.className = "hoja-estado v-aviso";
    aviso.textContent = TQ("qr.aviso", "Quien escanee este código puede manejar tu ordenador: no lo enseñes a nadie.");
    cuerpo.replaceChildren(qr, otra, aviso);
  }
  if (location.hash === "#vincular") {  // al acabar el instalador: el código ya a la vista
    history.replaceState(null, "", location.pathname + location.search);
    abrirVincular();
  }

  // ================= gráficos =================
  function svg(w, h, cuerpo) { return `<svg viewBox="0 0 ${w} ${h}" class="graf" preserveAspectRatio="none" aria-hidden="true">${cuerpo}</svg>`; }
  function anillo(pct, grande, peque, color) {
    const r = 40, c = 2 * Math.PI * r, p = Math.max(0, Math.min(100, pct || 0));
    return `<div class="anillo"><svg viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="50" r="${r}" fill="none" stroke="var(--cristal-borde)" stroke-width="8"/>`
      + `<circle cx="50" cy="50" r="${r}" fill="none" stroke="${color || "var(--hielo)"}" stroke-width="8" stroke-linecap="round" stroke-dasharray="${(p / 100) * c} ${c}" transform="rotate(-90 50 50)"/></svg>`
      + `<span class="anillo-v">${esc(grande)}</span><span class="anillo-n">${esc(peque)}</span></div>`;
  }
  function linea(series, max, alto = 60) {
    const W = 200, H = alto;
    const tope = Math.max(max || 0, ...series.flatMap((s) => s.v), 1);
    return svg(W, H, series.map((s) => {
      if (s.v.length < 2) return "";
      const pts = s.v.map((y, i) => `${(i / (s.v.length - 1)) * W},${H - 2 - (y / tope) * (H - 6)}`);
      return `<polygon points="0,${H} ${pts.join(" ")} ${W},${H}" fill="${s.c}" opacity=".12"/>`
        + `<polyline points="${pts.join(" ")}" fill="none" stroke="${s.c}" stroke-width="2" vector-effect="non-scaling-stroke"/>`;
    }).join(""));
  }
  function barras(vals, max, color, alto = 70) {
    const W = 200, H = alto, n = Math.max(vals.length, 1), a = W / n;
    const tope = Math.max(max || 0, ...vals, 1);
    return svg(W, H, vals.map((y, i) => {
      const h = Math.max(1, (y / tope) * (H - 4));
      return `<rect x="${i * a + a * 0.18}" y="${H - h}" width="${a * 0.64}" height="${h}" rx="1.5" fill="${color || "var(--hielo)"}"/>`;
    }).join(""));
  }
  const fila = (nombre, pct, texto, color) => `<div class="u-fila"><span>${esc(nombre)}</span><i><b style="width:${Math.max(0, Math.min(100, pct))}%;${color ? `background:${color}` : ""}"></b></i><em>${esc(texto)}</em></div>`;
  const vel = (kbs) => (kbs >= 1024 ? `${(kbs / 1024).toFixed(1)} MB/s` : `${Math.round(kbs)} KB/s`);

  function pintarReloj(el) {
    const d = new Date(), h = d.getHours() % 12, m = d.getMinutes(), s = d.getSeconds();
    const mano = (ang, largo, ancho, color) => `<line x1="50" y1="50" x2="${50 + largo * Math.sin(ang)}" y2="${50 - largo * Math.cos(ang)}" stroke="${color}" stroke-width="${ancho}" stroke-linecap="round"/>`;
    let marcas = "";
    for (let i = 0; i < 12; i++) { const a = (i / 12) * 2 * Math.PI; marcas += `<line x1="${50 + 40 * Math.sin(a)}" y1="${50 - 40 * Math.cos(a)}" x2="${50 + 45 * Math.sin(a)}" y2="${50 - 45 * Math.cos(a)}" stroke="var(--hielo-suave)" stroke-width="${i % 3 ? 1.5 : 3}"/>`; }
    const idioma = (window.textos && window.textos.locale && window.textos.locale()) || "es-ES";
    el.innerHTML = `<div class="u-reloj"><svg viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="50" r="47" fill="none" stroke="var(--cristal-borde)" stroke-width="2"/>${marcas}`
      + mano(((h + m / 60) / 12) * 2 * Math.PI, 24, 4, "var(--niebla)") + mano(((m + s / 60) / 60) * 2 * Math.PI, 34, 3, "var(--hielo)")
      + mano((s / 60) * 2 * Math.PI, 38, 1.2, "var(--ambar)") + `<circle cx="50" cy="50" r="3" fill="var(--hielo)"/></svg>`
      + `<div><span class="u-grande">${d.toLocaleTimeString(idioma, { hour: "2-digit", minute: "2-digit" })}</span>`
      + `<span class="nota">${esc(d.toLocaleDateString(idioma, { weekday: "long", day: "numeric", month: "long" }))}</span></div></div>`;
  }
  function pintarTiempo(el, d) {
    const t = d && d.tiempo;
    if (!t) { el.innerHTML = SIN(historial.cpu.length < 3 ? T("cargando", "Cargando…") : T("sin_tiempo", "Sin datos del tiempo ahora mismo.")); return; }
    el.innerHTML = `<div class="u-cabeza"><span class="u-grande">${t.temp}°</span><span>${esc(t.cielo)}<br><span class="nota">↑ ${t.max}° · ↓ ${t.min}°${t.humedad != null ? ` · ${t.humedad} %` : ""} · ${t.viento} km/h</span></span></div>`
      + linea([{ v: t.horas.map((h) => h.temp), c: "var(--ambar)" }]) + barras(t.horas.map((h) => h.lluvia || 0), 100, "var(--hielo-suave)", 26)
      + `<div class="u-ejes"><span>${esc(t.horas[0] ? t.horas[0].hora : "")}</span><span>${esc(T("lluvia", "lluvia %"))}</span><span>${esc(t.horas.length ? t.horas[t.horas.length - 1].hora : "")}</span></div>`;
  }
  let midiendo = false;
  function pintarVelocidad(el, d) {
    const h = (d && d.velocidad) || [], u = h[h.length - 1];
    el.innerHTML = (u ? `<div class="u-tres"><span><b>${u.bajada_mbps}</b> Mb/s<em>${esc(T("bajada", "bajada"))}</em></span><span><b>${u.subida_mbps}</b> Mb/s<em>${esc(T("subida", "subida"))}</em></span><span><b>${u.ping_ms ?? "–"}</b> ms<em>ping</em></span></div>`
      + linea([{ v: h.map((x) => x.bajada_mbps), c: "var(--hielo)" }, { v: h.map((x) => x.subida_mbps), c: "var(--ambar)" }], 0, 50)
      : SIN(T("sin_velocidad", "Aún no se ha medido.")))
      + `<button class="boton" type="button" ${midiendo ? "disabled" : ""}>${esc(midiendo ? T("midiendo", "Midiendo… (unos 20 s)") : T("medir", "Medir ahora"))}</button>`;
    el.querySelector("button").onclick = async () => {
      midiendo = true; refrescarUtils();
      try {
        const r = await fetch("utilidades/velocidad", { method: "POST" });
        const x = await r.json();
        if (datos && x && !x.error) datos.velocidad = [...(datos.velocidad || []), x];
      } catch (e) { /* sin red */ }
      midiendo = false; refrescarUtils();
    };
  }
  function pintarGrafica(el, d) {
    const g = d && d.grafica;
    if (!g) { el.innerHTML = SIN(historial.cpu.length < 3 ? T("cargando", "Cargando…") : T("sin_grafica", "No se puede leer la gráfica.")); return; }
    el.innerHTML = `<div class="u-cabeza">${anillo(g.uso, `${Math.round(g.uso)}%`, T("uso", "uso"))}<span><b class="u-grande">${(g.memoria_mb / 1024).toFixed(1)} GB</b><br><span class="nota">${esc(T("mem_grafica", "memoria de la gráfica"))}</span></span></div>`
      + linea([{ v: historial.gpu, c: "var(--hielo)" }], 100, 46);
  }
  function pintarNucleos(el, d) {
    if (!d) return;
    const media = d.nucleos.reduce((a, b) => a + b, 0) / Math.max(d.nucleos.length, 1);
    el.innerHTML = `<div class="u-cabeza"><span class="u-grande">${Math.round(media)}%</span><span class="nota">${d.nucleos.length} ${esc(T("nucleos", "núcleos"))}${d.frecuencia_mhz ? ` · ${(d.frecuencia_mhz / 1000).toFixed(2)} GHz` : ""}</span></div>`
      + barras(d.nucleos, 100) + linea([{ v: historial.cpu, c: "var(--hielo)" }], 100, 36);
  }
  function pintarProcesos(el, d) {
    if (!d) return;
    const tope = Math.max(...d.procesos.map((p) => p.cpu), 5);
    el.innerHTML = d.procesos.map((p) => fila(p.nombre.replace(/\.exe$/i, ""), (p.cpu / tope) * 100, `${p.cpu}% · ${p.ram_mb >= 1024 ? `${(p.ram_mb / 1024).toFixed(1)} GB` : `${p.ram_mb} MB`}`)).join("");
  }
  function pintarDiscos(el, d) {
    if (!d) return;
    el.innerHTML = `<div class="u-anillos">${d.discos.map((x) => anillo(100 - x.pct_libre, x.letra, `${Math.round(x.libre_gb)} GB ${T("libres", "libres")}`, x.pct_libre < 10 ? "var(--coral)" : x.pct_libre < 20 ? "var(--ambar)" : "var(--hielo)")).join("")}</div>`;
  }
  function pintarRed(el, d) {
    if (!d) return;
    el.innerHTML = `<div class="u-tres"><span><b>${vel(d.red.bajada_kbs)}</b><em>↓ ${esc(T("bajada", "bajada"))}</em></span><span><b>${vel(d.red.subida_kbs)}</b><em>↑ ${esc(T("subida", "subida"))}</em></span></div>`
      + linea([{ v: historial.red_b, c: "var(--hielo)" }, { v: historial.red_s, c: "var(--ambar)" }])
      + `<p class="nota">${esc(T("desde_arranque", "Desde que se encendió"))}: ↓ ${d.red.total_bajado_gb} GB · ↑ ${d.red.total_subido_gb} GB</p>`;
  }
  function pintarAparatos(el, d) {
    if (!d) return;
    if (!d.aparatos) { el.innerHTML = SIN(T("cargando", "Cargando…")); return; }
    el.innerHTML = `<div class="u-cabeza"><span class="u-grande">${d.aparatos.length}</span><span class="nota">${esc(T("aparatos_nota", "aparatos conectados a tu red ahora"))}</span></div>`
      + `<div class="u-puntos">${d.aparatos.map((a) => `<span title="${esc(a.ip)} · ${esc(a.mac)}">${esc(a.ip.split(".").pop())}</span>`).join("")}</div>`;
  }
  function pintarEncendido(el, d) {
    if (!d) return;
    const s = d.encendido_s, dd = Math.floor(s / 86400), hh = Math.floor((s % 86400) / 3600), mm = Math.floor((s % 3600) / 60);
    el.innerHTML = `<div class="u-cabeza">${anillo(((s % 86400) / 86400) * 100, `${dd}d`, `${hh}h ${mm}m`)}<span class="nota">${esc(T("encendido_desde", "Encendido desde el"))} ${esc(d.encendido_desde)}</span></div>`;
  }
  function pintarAgenda(el, d) {
    if (!d) return;
    const a = (d.agenda || []).slice().sort((x, y) => String(x.cuando).localeCompare(String(y.cuando)));
    el.innerHTML = a.length ? `<ul class="pc-lista">${a.map((x) => `<li><span>${esc(x.texto || x.tipo)}</span><b>${esc(String(x.cuando || "").replace("T", " ").slice(5, 16))}</b></li>`).join("")}</ul>`
      : SIN(T("sin_agenda", "Nada pendiente. Díselo a Nexo: «pon una alarma a las 8»."));
  }
  function pintarListas(el, d) {
    if (!d) return;
    const ls = Object.entries(d.listas || {});
    el.innerHTML = ls.length ? ls.map(([n, cosas]) => `<h3>${esc(n)} <span class="nota">${cosas.length}</span></h3><ul class="pc-lista">${cosas.map((c) => `<li><span>${esc(c)}</span></li>`).join("")}</ul>`).join("")
      : SIN(T("sin_listas", "Sin listas. Díselo a Nexo: «apunta pan en la lista de la compra»."));
  }
  function pintarBateria(el, d) {
    const b = d && d.bateria;
    el.innerHTML = b ? anillo(b.pct, `${b.pct}%`, b.enchufado ? T("enchufado", "enchufado") : T("con_bateria", "con batería")) : SIN(T("sin_bateria", "Este ordenador no tiene batería."));
  }

  // ================= las utilidades nuevas =================
  const colorPct = (p) => (p >= 90 ? "var(--coral)" : p >= 75 ? "var(--ambar)" : "");
  const colorTemp = (t) => (t >= 85 ? "var(--coral)" : t >= 70 ? "var(--ambar)" : "var(--hielo)");
  function pintarTemperaturas(el) {
    const t = F.estado && F.estado.datos && F.estado.datos.temperaturas;
    if (!t || (t.cpu == null && t.gpu == null)) { el.innerHTML = SIN(T("sin_temp", "No se pueden leer las temperaturas.")); return; }
    const piezas = [];
    if (t.cpu != null) piezas.push(anillo(t.cpu, `${t.cpu}°`, T("procesador", "procesador"), colorTemp(t.cpu)));
    if (t.gpu != null) piezas.push(anillo(t.gpu, `${t.gpu}°`, T("grafica", "gráfica"), colorTemp(t.gpu)));
    const discos = Object.entries(t.discos || {});
    el.innerHTML = `<div class="u-anillos">${piezas.join("")}</div>`
      + discos.map(([n, v]) => fila(n, v, `${v}°`, colorTemp(v) === "var(--hielo)" ? "" : colorTemp(v))).join("");
  }
  function pintarMemoria(el) {
    const d = F.estado && F.estado.datos;
    if (!d) return;
    const usado = (d.ram_total_gb * d.ram_uso) / 100;
    el.innerHTML = `<div class="u-cabeza">${anillo(d.ram_uso, `${d.ram_uso}%`, T("en_uso", "en uso"), colorPct(d.ram_uso) || "var(--hielo)")}`
      + `<span><b class="u-grande">${usado.toFixed(1)} GB</b><br><span class="nota">${esc(T("de_total", "de"))} ${d.ram_total_gb} GB</span></span></div>`;
  }
  function pintarProcesador(el) {
    const d = F.estado && F.estado.datos;
    if (!d) return;
    el.innerHTML = `<div class="u-cabeza"><span class="u-grande">${Math.round(d.cpu_uso)}%</span>`
      + `<span class="nota">${esc(T("ultimo_minuto", "el último minuto"))}</span></div>`
      + linea([{ v: historial.cpu2 || [], c: "var(--hielo)" }], 100, 80);
  }
  function pintarSalud(el) {
    const s = F.estado && F.estado.datos && F.estado.datos.salud_discos;
    if (!s) return;
    if (!s.length) { el.innerHTML = SIN(T("sin_salud", "Windows no da la salud de los discos.")); return; }
    el.innerHTML = `<ul class="u-ias">${s.map((x) => {
      const bien = x.salud === "Healthy";
      return `<li class="${bien ? "" : "mal"}"><i></i><b>${esc(x.nombre)}</b><span></span><em>${esc(bien ? T("sano", "bien") : `${T("revisar", "revisar")} (${x.salud})`)}</em></li>`;
    }).join("")}</ul>`;
  }
  function pintarRamProcesos(el) {
    const p = F.estado && F.estado.datos && F.estado.datos.procesos;
    if (!p) return;
    const tope = Math.max(...p.map((x) => x.ram_mb), 1);
    el.innerHTML = p.slice(0, 8).map((x) => fila(x.nombre.replace(/\.exe$/i, ""), (x.ram_mb / tope) * 100,
      x.ram_mb >= 1024 ? `${(x.ram_mb / 1024).toFixed(1)} GB` : `${x.ram_mb} MB`)).join("");
  }
  function pintarAvisos(el) {
    const a = F.estado && F.estado.avisos;
    if (!a) return;
    el.innerHTML = a.length ? `<ul class="u-ias u-avisos">${a.map((x) => `<li class="nivel-${esc(x.nivel)}"><i></i><b>${esc(x.texto)}</b><span></span><em></em></li>`).join("")}</ul>`
      : `<div class="u-cabeza">${anillo(100, "✓", "", "var(--hielo)")}<span class="nota">${esc(T("sin_avisos", "Todo en orden: ningún aviso."))}</span></div>`;
  }
  function pintarClaudeAhora(el) {
    const v = F.estado && F.estado.vscode;
    if (!v) return;
    const pasos = (v.actividad || []).slice(-6).reverse();
    el.innerHTML = `<div class="u-cabeza"><span class="u-estado fase-${esc(v.fase || "")}"></span><span><b>${esc(T(`fase_${v.fase}`, v.trabajando ? "Trabajando" : "Esperando"))}</b>`
      + `${v.titulo ? `<br><span class="nota">${esc(v.titulo)}</span>` : ""}</span></div>`
      + (pasos.length ? `<ul class="pc-lista">${pasos.map((x) => `<li><span>${esc(x.texto)}</span></li>`).join("")}</ul>` : "");
  }
  function pintarConversacion(el) {
    const h = F.estado && F.estado.historial;
    if (!h) return;
    const ult = h.filter((x) => x.texto).slice(-6).reverse();
    el.innerHTML = ult.length ? `<ul class="u-charla">${ult.map((x) => `<li class="${x.quien === "tu" ? "tu" : "nexo"}"><em>${esc(x.hora || "")}</em><span>${esc(x.texto)}</span></li>`).join("")}</ul>`
      : SIN(T("sin_conversacion", "Todavía no le has dicho nada a Nexo hoy."));
  }

  // ---- gasto en las IA: saldos leídos de cada servicio (7 y 30 días) y lo gastado hoy de las gratuitas ----
  const PARA_IA = ["modelos_ia", "imagenes_video", "video", "voces", "voz_texto"];
  function cifra(v, unidad) {
    if (v == null) return "--";
    if (unidad === "usd") return `${v.toFixed(2)} $`;
    if (unidad === "caracteres") return `${Math.round(v).toLocaleString()} ${T("u_car", "car.")}`;
    return `${Math.round(v * 100) / 100} ${unidad === "creditos" ? T("creditos", "créditos") : unidad === "correos" ? T("correos", "correos") : unidad || ""}`;
  }
  function filasSaldo(lista) {
    const tope = Math.max(...lista.map((x) => x.gastado_30 || 0), 0);
    return lista.map((x) => fila(x.nombre, tope ? ((x.gastado_30 || 0) / tope) * 100 : 0,
      `${cifra(x.saldo, x.unidad)}${x.gastado_30 != null ? ` · 30 ${T("dias", "días")}: ${cifra(x.gastado_30, x.unidad)}` : ""}`,
      x.saldo <= 0 ? "var(--coral)" : "")).join("");
  }
  function pintarGastoIA(el) {
    if (!F.gastos || !F.ia) return;
    const medidos = (F.gastos.servicios || []).filter((x) => PARA_IA.includes(x.para) && x.estado === "medido");
    let h = medidos.length ? `<h3>${esc(T("de_pago", "De pago: saldo y gasto en 30 días"))}</h3>${filasSaldo(medidos)}`
      : SIN(T("sin_gasto", "Ningún servicio de pago con saldo leído."));
    const hoy = (F.ia.uso || []).filter((x) => x.nuestras || x.pct != null);
    if (hoy.length) {
      h += `<h3>${esc(T("hoy_gratis", "Hoy, las gratuitas"))}</h3>` + hoy.map((x) => fila(x.nombre, x.pct || 0,
        x.pct != null ? `${x.pct}% · ${T("quedan", "quedan")} ${x.quedan}` : `${x.nuestras} ${T("peticiones", "peticiones")}`,
        colorPct(x.pct || 0))).join("");
    }
    el.innerHTML = h;
  }
  function pintarSaldos(el) {
    if (!F.gastos) return;
    const medidos = (F.gastos.servicios || []).filter((x) => x.estado === "medido");
    const otros = (F.gastos.servicios || []).filter((x) => x.estado !== "medido");
    el.innerHTML = (medidos.length ? filasSaldo(medidos) : SIN(T("sin_saldos", "Ningún saldo leído todavía.")))
      + (otros.length ? `<p class="nota">${esc(T("sin_contador_n", "Sin contador de saldo"))}: ${otros.map((x) => esc(x.nombre)).join(", ")}</p>` : "");
  }
  function pintarFijos(el) {
    if (!F.gastos) return;
    const f = (F.gastos.fijos || []).filter((x) => x.importe != null);
    if (!f.length) { el.innerHTML = SIN(T("sin_fijos", "Ningún gasto fijo apuntado.")); return; }
    const SIMBOLO = { EUR: "€", USD: "$", BRL: "R$" };
    const alMes = (x) => (x.periodo === "año" ? x.importe / 12 : x.importe);
    const tope = Math.max(...f.map(alMes), 1);
    const monedas = [...new Set(f.map((x) => x.moneda))];
    const total = monedas.map((m) => `${f.filter((x) => x.moneda === m).reduce((a, x) => a + alMes(x), 0).toFixed(2)} ${SIMBOLO[m] || m}`).join(" + ");
    el.innerHTML = `<div class="u-cabeza"><span class="u-grande">${esc(total)}</span><span class="nota">${esc(T("al_mes", "al mes"))}</span></div>`
      + f.map((x) => fila(x.nombre, (alMes(x) / tope) * 100, `${x.importe.toFixed(2)} ${SIMBOLO[x.moneda] || x.moneda} / ${x.periodo === "año" ? T("ano", "año") : T("mes", "mes")}`)).join("");
  }
  function pintarIAUltimo(el) {
    if (!F.ia) return;
    const fotos = (F.ia.resultados || []).flatMap((r) => (r.adjuntos || []).filter((a) => a.tipo === "imagen")).slice(0, 6);
    const ultimo = (F.ia.resultados || [])[0];
    el.innerHTML = (fotos.length ? `<div class="u-fotos">${fotos.map((a) => `<a href="${esc(a.url)}" target="_blank" rel="noopener"><img src="${esc(a.url)}" alt="${esc(a.titulo || "")}" loading="lazy"></a>`).join("")}</div>` : "")
      + (ultimo ? `<p class="nota">${esc(T("ultima_peticion", "Lo último que le pediste"))}: ${esc(ultimo.pregunta || "")}</p>` : SIN(T("sin_ia", "La IA aún no ha creado nada.")));
  }
  function pintarCalendario(el) {
    const idioma = (window.textos && window.textos.locale && window.textos.locale()) || "es-ES";
    const hoy = new Date(), y = hoy.getFullYear(), m = hoy.getMonth();
    const primero = (new Date(y, m, 1).getDay() + 6) % 7, dias = new Date(y, m + 1, 0).getDate();
    const nombres = Array.from({ length: 7 }, (_, i) => new Date(2024, 0, 1 + i).toLocaleDateString(idioma, { weekday: "narrow" }));
    let celdas = nombres.map((n) => `<b>${esc(n)}</b>`).join("") + "<span></span>".repeat(primero);
    for (let d = 1; d <= dias; d++) celdas += `<span class="${d === hoy.getDate() ? "hoy" : ""}">${d}</span>`;
    el.innerHTML = `<p class="u-mes">${esc(hoy.toLocaleDateString(idioma, { month: "long", year: "numeric" }))}</p><div class="u-calendario">${celdas}</div>`;
  }

  // ---- todas las IA que usa Nexo: para qué, si es gratis o de pago y si está lista (clave puesta o en el ordenador) ----
  const IAS = [
    { id: "claude", n: "Claude", para: "ia_claude", tipo: "suscripcion", siempre: true },
    { id: "groq", n: "Groq", para: "ia_groq", tipo: "gratis" },
    { id: "cerebras", n: "Cerebras", para: "ia_cerebras", tipo: "gratis" },
    { id: "gemini", n: "Gemini", para: "ia_gemini", tipo: "gratis" },
    { id: "cloudflare", n: "Cloudflare FLUX", para: "ia_cloudflare", tipo: "gratis" },
    { id: "kie", n: "kie.ai", para: "ia_kie", tipo: "pago" },
    { id: "whisper", n: "Whisper", para: "ia_whisper", tipo: "local", siempre: true },
    { id: "voz", n: "Edge TTS", para: "ia_voz", tipo: "gratis", siempre: true },
  ];
  const PARA_ES = { ia_claude: "El cerebro: VS Code y lo difícil", ia_groq: "Manos: hace lo que pides en el ordenador",
    ia_cerebras: "Manos, si Groq no contesta", ia_gemini: "Ve la pantalla, lee fotos y busca", ia_cloudflare: "Crea imágenes",
    ia_kie: "Imágenes y vídeos de calidad", ia_whisper: "Entiende lo que dices", ia_voz: "La voz de Nexo",
    g_para_modelos_ia: "Modelos de IA", g_para_imagenes_video: "Imágenes y vídeos", g_para_video: "Vídeo",
    g_para_voces: "Voces", g_para_voz_texto: "Voz a texto" };
  const TIPO_ES = { suscripcion: "suscripción", gratis: "gratis", pago: "de pago", local: "en el ordenador" };
  function pintarIAs(el) {
    if (!F.gastos || !F.ia) return;
    const conClave = new Set((F.gastos.servicios || []).map((x) => x.id));
    const usoHoy = Object.fromEntries((F.ia.uso || []).map((x) => [x.nombre.toLowerCase(), x]));
    const lista = IAS.map((x) => ({ ...x, lista: x.siempre || conClave.has(x.id), hoy: usoHoy[x.id] }));
    for (const x of F.gastos.servicios || []) {  // las demás IA con su clave guardada (OpenRouter, Mistral, Runway…)
      if (PARA_IA.includes(x.para) && !IAS.some((y) => y.id === x.id)) lista.push({ id: x.id, n: x.nombre, para: `g_para_${x.para}`, tipo: x.estado === "sin_contador" ? "gratis" : "pago", lista: true });
    }
    const n = lista.filter((x) => x.lista).length;
    el.innerHTML = `<div class="u-cabeza">${anillo((n / lista.length) * 100, `${n}/${lista.length}`, T("listas_ia", "listas"))}`
      + `<span class="nota">${esc(T("ias_nota", "IA que usa Nexo. Las grises no tienen la clave puesta."))}</span></div>`
      + `<ul class="u-ias">${lista.map((x) => `<li class="${x.lista ? "" : "apagada"}"><i></i><b>${esc(x.n)}</b>`
        + `<span>${esc(T(x.para, PARA_ES[x.para] || x.para))}</span>`
        + `<em class="tipo-${x.tipo}">${esc(T(`tipo_${x.tipo}`, TIPO_ES[x.tipo]))}${x.hoy && x.hoy.nuestras ? ` · ${x.hoy.nuestras} ${esc(T("hoy", "hoy"))}` : ""}</em></li>`).join("")}</ul>`;
  }

  // ================= pestaña Ordenadores: un recuadro por ordenador, con bloques dentro =================
  const tarjetas = {};
  function tarjeta(id, grupo) {
    if (tarjetas[id]) return tarjetas[id];
    const s = document.createElement("section");
    s.className = "ventana equipo"; s.dataset.grupo = grupo; s.dataset.id = id;
    s.innerHTML = `<h2></h2><div class="eq-cuerpo">${SIN(T("cargando", "Cargando…"))}</div>`;
    tarjetas[id] = s; ventanas.push(s); lienzo.appendChild(s); ponerX(s);
    return s;
  }
  const dl = (filas) => `<dl class="eq-datos">${filas.filter((f) => f[1] != null && f[1] !== "").map(([k, v]) => `<dt>${esc(k)}</dt><dd title="${esc(v)}">${esc(v)}</dd>`).join("")}</dl>`;
  const bloque = (titulo, h, ancho) => (h ? `<section class="eq-bloque${ancho ? " ancho" : ""}"><h3 class="eq-t">${esc(titulo)}</h3>${h}</section>` : "");
  const duracion = (seg) => { const d = Math.floor(seg / 86400), h = Math.floor((seg % 86400) / 3600), m = Math.floor((seg % 3600) / 60); return d ? `${d} d ${h} h` : `${h} h ${m} min`; };
  const cabeza = (nombre, sub, estadoTxt, trabajando, apagado) => `<div class="eq-cabeza"><span class="u-estado ${apagado ? "apagado" : trabajando ? "fase-trabajando" : "fase-reposo"}"></span>`
    + `<div><b class="eq-nombre">${esc(nombre)}</b>${sub ? `<span class="eq-sub">${esc(sub)}</span>` : ""}<p class="eq-frase">${esc(estadoTxt)}</p></div></div>`;
  const avisosHtml = (a) => (a && a.length ? `<ul class="u-ias u-avisos">${a.map((x) => `<li class="nivel-${esc(x.nivel)}"><i></i><b>${esc(x.texto)}</b><span></span><em></em></li>`).join("")}</ul>`
    : `<p class="eq-bien">✓ ${esc(T("sin_avisos", "Todo en orden: ningún aviso."))}</p>`);
  const anillosDiscos = (ds) => `<div class="u-anillos">${ds.map((x) => anillo(100 - x.pct_libre, x.letra, `${Math.round(x.libre_gb)} GB ${T("libres", "libres")}`, x.pct_libre < 10 ? "var(--coral)" : x.pct_libre < 20 ? "var(--ambar)" : "var(--hielo)")).join("")}</div>`;
  const redHtml = (r) => (r ? `<div class="u-tres"><span><b>${vel(r.bajada_kbs)}</b><em>↓ ${esc(T("bajada", "bajada"))}</em></span><span><b>${vel(r.subida_kbs)}</b><em>↑ ${esc(T("subida", "subida"))}</em></span></div>` : "");

  function pintarPrincipal() {
    const e = F.estado && F.estado.datos, u = datos;
    if (!e) return null;
    const s = (u && u.sistema) || {}, t = e.temperaturas || {};
    const trabajando = e.cpu_uso >= 40;
    const anillos = [anillo(e.cpu_uso, `${Math.round(e.cpu_uso)}%`, T("procesador", "procesador"), colorPct(e.cpu_uso) || "var(--hielo)"),
      anillo(e.ram_uso, `${e.ram_uso}%`, T("memoria", "memoria"), colorPct(e.ram_uso) || "var(--hielo)")];
    if (t.cpu != null) anillos.push(anillo(t.cpu, `${t.cpu}°`, T("temp_cpu", "temp. procesador"), colorTemp(t.cpu)));
    if (t.gpu != null) anillos.push(anillo(t.gpu, `${t.gpu}°`, T("temp_gpu", "temp. gráfica"), colorTemp(t.gpu)));
    if (u && u.grafica) anillos.push(anillo(u.grafica.uso, `${Math.round(u.grafica.uso)}%`, T("grafica", "gráfica")));
    const procs = ((u && u.procesos) || []).slice(0, 5);
    const salud = (e.salud_discos || []).length ? `<ul class="u-ias">${e.salud_discos.map((x) => `<li class="${x.salud === "Healthy" ? "" : "mal"}"><i></i><b>${esc(x.nombre)}</b><span></span><em>${esc(x.salud === "Healthy" ? T("sano", "bien") : x.salud)}</em></li>`).join("")}</ul>` : "";
    return cabeza(s.nombre || T("este_pc", "Este ordenador"), `${T("principal", "principal")}${s.so ? ` · ${s.so}` : ""}`,
      trabajando ? `${T("trabajando", "Trabajando")}: ${T("procesador", "procesador")} ${Math.round(e.cpu_uso)}%` : T("en_reposo", "En reposo"), trabajando, false)
      + `<div class="eq-bloques">`
      + bloque(T("uso_ahora", "Uso ahora"), `<div class="u-anillos eq-anillos">${anillos.join("")}</div>` + linea([{ v: historial.cpu2 || [], c: "var(--hielo)" }], 100, 70), true)
      + bloque(T("sistema", "Sistema"), dl([[T("procesador_m", "Procesador"), s.cpu], [T("grafica_m", "Tarjeta gráfica"), s.grafica],
        [T("memoria_m", "Memoria"), `${e.ram_total_gb} GB`], [T("nucleos_m", "Núcleos"), u && u.nucleos ? u.nucleos.length : null],
        [T("encendido_m", "Encendido"), e.dias_encendido != null ? duracion(e.dias_encendido * 86400) : null]]), true)
      + bloque(T("u_procesos", "Lo que más gasta"), procs.map((x) => fila(x.nombre.replace(/\.exe$/i, ""), x.cpu, `${x.cpu}% · ${x.ram_mb} MB`)).join(""), true)
      + bloque(T("u_discos", "Discos"), (e.discos || []).length ? anillosDiscos(e.discos) : "")
      + bloque(T("u_red", "Red en directo"), redHtml(e.red))
      + bloque(T("u_salud", "Salud de los discos"), salud)
      + bloque(T("u_avisos", "Avisos del ordenador"), avisosHtml(F.estado.avisos))
      + `</div>`;
  }

  function pintarOficina(f) {
    const d = f.datos;
    if (!f.encendido || !d) {
      return cabeza(f.nombre, "", f.frase || T("apagado", "Apagado o sin conexión"), false, true)
        + `<div class="eq-apagado">${anillo(0, "—", T("sin_conexion", "sin conexión"), "var(--niebla-baja)")}<p class="nota">${esc(T("apagado_nota", "Cuando vuelva a estar encendido y conectado, sus datos salen aquí solos."))}</p></div>`;
    }
    const s = d.sistema || {}, h = f.historial || [];
    const anillos = [anillo(d.cpu, `${Math.round(d.cpu)}%`, T("procesador", "procesador"), colorPct(d.cpu) || "var(--hielo)"),
      anillo(d.ram_pct, `${Math.round(d.ram_pct)}%`, T("memoria", "memoria"), colorPct(d.ram_pct) || "var(--hielo)")];
    if (d.temp != null) anillos.push(anillo(d.temp, `${Math.round(d.temp)}°`, T("temp_cpu", "temp. procesador"), colorTemp(d.temp)));
    anillos.push(anillo(d.disco_pct, `${Math.round(d.disco_libre_gb)} GB`, T("disco_libre", "disco libre"), d.disco_pct > 90 ? "var(--coral)" : "var(--hielo)"));
    const serv = Object.entries(d.servicios || {});
    const c = d.cola;
    return cabeza(f.nombre, s.so || "", f.frase, f.trabajando, false)
      + `<div class="eq-bloques">`
      + bloque(T("uso_ahora", "Uso ahora"), `<div class="u-anillos eq-anillos">${anillos.join("")}</div>`
        + (h.length > 1 ? linea([{ v: h.map((x) => x.cpu || 0), c: "var(--hielo)" }, { v: h.map((x) => x.ram || 0), c: "#4FB6C4" }, { v: h.map((x) => x.temp || 0), c: "var(--ambar)" }], 100, 70)
        + `<p class="nota eq-leyenda"><i style="background:var(--hielo)"></i>${esc(T("procesador", "procesador"))} <i style="background:#4FB6C4"></i>${esc(T("memoria", "memoria"))} <i style="background:var(--ambar)"></i>${esc(T("temperatura", "temperatura"))} · ${esc(T("ultima_hora", "la última hora"))}</p>` : ""), true)
      + bloque(T("sistema", "Sistema"), dl([[T("procesador_m", "Procesador"), s.cpu], [T("nucleo_linux", "Núcleo de Linux"), s.nucleo],
        [T("nombre_equipo", "Nombre del equipo"), s.nombre], [T("memoria_m", "Memoria"), `${d.ram_total_gb} GB`], [T("nucleos_m", "Núcleos"), d.nucleos],
        [T("carga", "Carga"), d.carga != null ? d.carga.toFixed(2) : null], [T("encendido_m", "Encendido"), d.uptime_s != null ? duracion(d.uptime_s) : null]]), true)
      + bloque(T("u_procesos", "Lo que más gasta"), (d.procesos || []).slice(0, 5).map((x) => fila(x.nombre, x.cpu, `${x.cpu}% · ${x.ram}% ${T("ram", "RAM")}`)).join(""), true)
      + bloque(T("tareas", "Tareas"), c ? `<div class="u-tres"><span><b>${(c.en_curso || []).length}</b><em>${esc(T("en_curso", "en curso"))}</em></span><span><b>${c.pendiente}</b><em>${esc(T("pendientes", "pendientes"))}</em></span><span><b>${c.hechas_hoy}</b><em>${esc(T("hechas_hoy", "hechas hoy"))}</em></span></div>`
        + (c.en_curso || []).map((x) => `<p class="nota">▸ ${esc(x.tipo)}: ${esc(x.objetivo || "")}</p>`).join("") : "")
      + bloque(T("servicios", "Servicios"), serv.length ? `<div class="eq-servicios">${serv.map(([n, v]) => `<span class="${v === "active" ? "ok" : "mal"}">${esc(n)}</span>`).join("")}</div>` : "")
      + bloque(T("u_avisos", "Avisos del ordenador"), avisosHtml(f.avisos), true)
      + `</div>`;
  }

  function pintarEquipos() {
    if (vistaActual !== "ordenadores") return;
    let recolocar = false;
    const poner = (id, nombre, html, ancho) => {  // ancho: 1 encendido, .55 apagado (columna estrecha)
      const v = tarjeta(id, "equipos");
      if (!v.dataset.puesta) { v.dataset.puesta = "1"; recolocar = true; }
      if (v.dataset.ancho !== String(ancho)) { if (v.dataset.ancho) recolocar = true; v.dataset.ancho = String(ancho); }
      const h = v.querySelector("h2"); if (h.textContent !== nombre) h.textContent = nombre;
      if (html != null) v.querySelector(".eq-cuerpo").innerHTML = html;
    };
    const s = (datos && datos.sistema) || {};
    poner("equipo-principal", s.nombre || T("este_pc", "Este ordenador"), F.estado && datos ? pintarPrincipal() : null, 1);
    for (const f of Array.isArray(F.oficina) ? F.oficina : []) poner(`equipo-${f.id}`, f.nombre, pintarOficina(f), f.encendido && f.datos ? 1 : 0.5);
    for (const e of Array.isArray(F.equipos) ? F.equipos : []) {  // otros ordenadores con Nexo instalado
      poner(`equipo-nexo-${e.id}`, e.nombre, cabeza(e.nombre, T("con_nexo", "con Nexo"), T("otro_nexo", "Ordenador con su propio Nexo, vinculado a este."), false, false), 0.55);
    }
    const a = tarjeta("equipo-anadir", "anadir");
    if (!a.dataset.puesta) {
      a.dataset.puesta = "1"; recolocar = true;
      a.querySelector("h2").textContent = T("anadir_pc", "Añadir ordenador");
      a.querySelector(".eq-cuerpo").innerHTML = `<button class="eq-mas" type="button" aria-label="${esc(T("anadir_pc", "Añadir ordenador"))}">+</button>`
        + `<p class="nota">${esc(T("anadir_nota", "Vincula otro ordenador con Nexo: en él pulsa «Vincular móvil» y copia aquí la dirección y el número."))}</p>`;
      a.querySelector(".eq-mas").onclick = () => { const b = document.querySelector(".pc-recuadro.anadir"); if (b) b.click(); };
    }
    if (recolocar) { delete todo.ordenadores; colocar(false); }
  }

  function refrescarUtils() {
    pintarEquipos();
    const enCatalogo = vistaActual === "utilidades";
    for (const u of UTILS) {
      const v = utilVentanas[u.k];
      if (v && v.style.display !== "none" && listo(u)) u.pintar(v.querySelector(".util-cuerpo"), datos);
      if (enCatalogo) { const f = catalogo.querySelector(`.cat-ficha[data-util="${u.k}"] .util-cuerpo`); if (f && listo(u)) u.pintar(f, datos); }
    }
  }
  const utilsAVista = () => {
    if (vistaActual === "utilidades") return UTILS;
    const vis = visibles(vistaActual);
    return UTILS.filter((u) => utilVentanas[u.k] && vis.includes(utilVentanas[u.k]));
  };
  const necesita = (f) => (vistaActual === "ordenadores" && ["estado", "datos", "oficina"].includes(f))
    || utilsAVista().some((u) => fuentesDe(u).includes(f));
  function hayUtilsAVista() { return necesita("datos"); }
  // estado (3 s), gastos (1 min) e IA (30 s): solo si alguna utilidad a la vista lo usa
  const cuando = {};
  async function pedirFuentes() {
    if (document.hidden) return;
    for (const [f, [ruta, cada]] of Object.entries(FUENTES)) {
      if (!necesita(f) || Date.now() - (cuando[f] || 0) < cada) continue;
      cuando[f] = Date.now();
      try {
        const r = await fetch(ruta, { cache: "no-store" });
        if (!r.ok) continue;
        const primera = !F[f];
        F[f] = await r.json();
        if (f === "oficina") {  // la ficha entera de cada uno (sistema, servicios, tareas, historial) y los otros Nexo
          F.oficina = await Promise.all((Array.isArray(F.oficina) ? F.oficina : []).map((x) =>
            fetch(`oficina/${encodeURIComponent(x.id)}`, { cache: "no-store" }).then((q) => (q.ok ? q.json() : x)).catch(() => x)));
          try { const q = await fetch("equipos", { cache: "no-store" }); F.equipos = q.ok ? await q.json() : []; } catch (e) { F.equipos = F.equipos || []; }
        }
        if (f === "estado" && F.estado.datos) { historial.cpu2 = historial.cpu2 || []; historial.cpu2.push(F.estado.datos.cpu_uso); if (historial.cpu2.length > 60) historial.cpu2.shift(); }
        if (primera && vistaActual === "utilidades") pintarCatalogo();
        refrescarUtils();
      } catch (e) { cuando[f] = 0; /* sin conexión: se reintenta */ }
    }
  }
  setInterval(pedirFuentes, 1000);
  let pidiendo = false;
  async function pedirDatos() {
    if (pidiendo || document.hidden || !hayUtilsAVista()) return;
    pidiendo = true;
    try {
      const r = await fetch("utilidades/datos", { cache: "no-store" });
      if (!r.ok) return;
      const primera = !datos;
      datos = await r.json();
      const media = datos.nucleos.reduce((a, b) => a + b, 0) / Math.max(datos.nucleos.length, 1);
      const meter = (k, v) => { historial[k].push(v); if (historial[k].length > 60) historial[k].shift(); };
      meter("cpu", media); meter("red_b", datos.red.bajada_kbs); meter("red_s", datos.red.subida_kbs);
      if (datos.grafica) meter("gpu", datos.grafica.uso);
      if (primera && vistaActual === "utilidades") pintarCatalogo();
      refrescarUtils();
    } catch (e) { /* sin conexión: se reintenta */ } finally { pidiendo = false; }
  }
  setInterval(pedirDatos, 3000);
  setInterval(() => { for (const el of document.querySelectorAll('[data-util="reloj"] .util-cuerpo')) if (el.offsetParent) pintarReloj(el); }, 1000);

  let cuadrarT = null;
  addEventListener("resize", () => {
    aplicar();
    clearTimeout(cuadrarT);
    cuadrarT = setTimeout(() => { if (!tocado[vistaActual] && vistaActual !== "utilidades") colocar(true); }, 250);
  });
  requestAnimationFrame(() => { mostrar(); pedirDatos(); });
  setTimeout(() => colocar(false), 1500);  // cuando ya han llegado los datos, para los recuadros nuevos
})();
