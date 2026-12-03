"""Genera cerebro/catalogo.json: las habilidades que el instalador pone en el cerebro de Claude del cliente, con su grupo,
de dónde salen (para copiar su licencia o descargarlas de su origen) y para qué sirven en es/en/pt (punto 15).

Todas las del dueño menos las de inversores y ayudas (seed-*), que él dejó fuera. Las que no traen fichero de
licencia no se copian: se descargan al instalar desde su repositorio oficial.

    python instalador/cerebro/hacer_catalogo.py
"""
import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent

GRUPOS = {
    "redes": {"es": "Redes sociales", "en": "Social media", "pt": "Redes sociais"},
    "marketing": {"es": "Marketing y ventas", "en": "Marketing and sales", "pt": "Marketing e vendas"},
    "diseno": {"es": "Diseño y webs", "en": "Design and websites", "pt": "Design e sites"},
    "medios": {"es": "Imagen, vídeo y sonido", "en": "Image, video and sound", "pt": "Imagem, vídeo e som"},
    "oficina": {"es": "Documentos y oficina", "en": "Documents and office", "pt": "Documentos e escritório"},
    "tecnica": {"es": "Programas y sistemas", "en": "Software and systems", "pt": "Programas e sistemas"},
}

# origen: "anthropic" (de claude.ai, en skills/synced/*/<id>), "propia" (nuestra), "carpeta" (trae su LICENSE dentro), "licencia:<ruta>" (LICENSE de su familia, se copia
# dentro), "descargar:<repo>/<carpeta>" (sin LICENSE: se baja de su repositorio al instalar)
SMS = "licencia:caption-writer-sms/LICENSE-blacktwist"
MKT = "licencia:social/LICENSE-marketingskills"
REP = "licencia:repurpose/LICENSE-repurpose"

H = [
    # ---- redes sociales ----
    ("post-writer-sms", "redes", SMS, "Escribe publicaciones para cualquier red", "Writes posts for any social network", "Escreve posts para qualquer rede"),
    ("caption-writer-sms", "redes", SMS, "Textos para fotos y vídeos de Instagram, TikTok…", "Captions for Instagram, TikTok photos and videos", "Legendas para fotos e vídeos do Instagram, TikTok…"),
    ("carousel-writer-sms", "redes", SMS, "Carruseles de varias diapositivas", "Multi-slide carousels", "Carrosséis de vários slides"),
    ("hook-writer-sms", "redes", SMS, "Primeras frases que enganchan", "Opening lines that hook people", "Primeiras frases que prendem a atenção"),
    ("thread-writer-sms", "redes", SMS, "Hilos para X, Threads y LinkedIn", "Threads for X, Threads and LinkedIn", "Fios para X, Threads e LinkedIn"),
    ("content-strategy-sms", "redes", SMS, "Decide de qué publicar", "Decides what to post about", "Decide sobre o que postar"),
    ("content-calendar-sms", "redes", SMS, "Calendario de publicaciones", "Posting calendar", "Calendário de publicações"),
    ("content-repurposer-sms", "redes", SMS, "Convierte un contenido en varios formatos", "Turns one piece into many formats", "Transforma um conteúdo em vários formatos"),
    ("platform-strategy-sms", "redes", SMS, "Qué funciona en cada red", "What works on each network", "O que funciona em cada rede"),
    ("performance-analyzer-sms", "redes", SMS, "Mide cómo van tus publicaciones", "Measures how your posts perform", "Mede como vão seus posts"),
    ("audience-growth-tracker-sms", "redes", SMS, "Sigue cómo crecen tus seguidores", "Tracks your follower growth", "Acompanha o crescimento dos seguidores"),
    ("content-pattern-analyzer-sms", "redes", SMS, "Encuentra qué contenido funciona mejor", "Finds which content works best", "Descobre qual conteúdo funciona melhor"),
    ("optimization-advisor-sms", "redes", SMS, "Te dice qué mejorar en tus redes", "Tells you what to improve", "Diz o que melhorar nas suas redes"),
    ("social-media-context-sms", "redes", SMS, "Recuerda tu marca, tu tono y tu público", "Remembers your brand, tone and audience", "Lembra sua marca, tom e público"),
    ("social", "redes", "carpeta", "Contenido para LinkedIn, X, Instagram y TikTok", "Content for LinkedIn, X, Instagram and TikTok", "Conteúdo para LinkedIn, X, Instagram e TikTok"),
    ("repurpose", "redes", "carpeta", "Saca publicaciones de un vídeo, blog o pódcast", "Turns a video, blog or podcast into posts", "Tira posts de um vídeo, blog ou podcast"),
    ("repurpose-calendar", "redes", REP, "Semana de publicaciones repartidas", "A week of staggered posts", "Semana de posts distribuídos"),
    ("repurpose-facebook", "redes", REP, "Adapta el contenido a Facebook", "Adapts content for Facebook", "Adapta o conteúdo ao Facebook"),
    ("repurpose-instagram", "redes", REP, "Adapta el contenido a Instagram", "Adapts content for Instagram", "Adapta o conteúdo ao Instagram"),
    ("repurpose-linkedin", "redes", REP, "Adapta el contenido a LinkedIn", "Adapts content for LinkedIn", "Adapta o conteúdo ao LinkedIn"),
    ("repurpose-reddit", "redes", REP, "Adapta el contenido a Reddit", "Adapts content for Reddit", "Adapta o conteúdo ao Reddit"),
    ("repurpose-seo", "redes", REP, "Etiquetas y palabras clave para cada red", "Hashtags and keywords for each network", "Hashtags e palavras-chave para cada rede"),
    ("repurpose-threads", "redes", REP, "Adapta el contenido a Threads", "Adapts content for Threads", "Adapta o conteúdo ao Threads"),
    ("repurpose-tiktok", "redes", REP, "Adapta el contenido a TikTok", "Adapts content for TikTok", "Adapta o conteúdo ao TikTok"),
    ("repurpose-twitter", "redes", REP, "Adapta el contenido a X (Twitter)", "Adapts content for X (Twitter)", "Adapta o conteúdo ao X (Twitter)"),
    ("repurpose-youtube", "redes", REP, "Adapta el contenido a YouTube", "Adapts content for YouTube", "Adapta o conteúdo ao YouTube"),
    ("publicar-redes", "redes", "propia", "Publica en Instagram, TikTok y YouTube", "Publishes on Instagram, TikTok and YouTube", "Publica no Instagram, TikTok e YouTube"),
    ("carruseles", "redes", "propia", "Diseña carruseles listos para subir", "Designs carousels ready to upload", "Cria carrosséis prontos para subir"),
    # ---- marketing y ventas ----
    ("copywriting", "marketing", MKT, "Textos de webs que venden", "Website copy that sells", "Textos de sites que vendem"),
    ("copy-editing", "marketing", MKT, "Corrige y mejora textos que ya tienes", "Edits and tightens your existing copy", "Revisa e melhora textos que você já tem"),
    ("cold-email", "marketing", MKT, "Correos a clientes nuevos que sí se contestan", "Cold emails that get replies", "E-mails para clientes novos que recebem resposta"),
    ("content-strategy", "marketing", MKT, "Plan de contenidos que trae clientes", "A content plan that brings customers", "Plano de conteúdo que traz clientes"),
    ("ai-seo", "marketing", MKT, "Que ChatGPT y Google te recomienden", "Gets you recommended by ChatGPT and Google", "Faz o ChatGPT e o Google recomendarem você"),
    ("seo-webs", "marketing", "propia", "Que tu web salga en Google", "Gets your website found on Google", "Faz seu site aparecer no Google"),
    ("launch", "marketing", MKT, "Prepara el lanzamiento de un producto", "Plans a product launch", "Prepara o lançamento de um produto"),
    ("marketing-psychology", "marketing", MKT, "Psicología para convencer sin engañar", "Persuasion that stays honest", "Psicologia para convencer sem enganar"),
    ("community-marketing", "marketing", MKT, "Crea y cuida una comunidad", "Builds and grows a community", "Cria e cuida de uma comunidade"),
    ("directory-submissions", "marketing", MKT, "Da de alta tu producto en directorios", "Lists your product in directories", "Cadastra seu produto em diretórios"),
    # ---- diseño y webs ----
    ("frontend-design", "diseno", "carpeta", "Webs con diseño propio, nada genérico", "Websites with a look of their own", "Sites com design próprio, nada genérico"),
    ("impeccable", "diseno", "carpeta", "Diseña, revisa y pule webs y apps", "Designs, reviews and polishes sites and apps", "Cria, revisa e lapida sites e apps"),
    ("taste-skill", "diseno", "carpeta", "Webs de empresa al nivel de las mejores", "Company websites at a top level", "Sites de empresa no nível dos melhores"),
    ("emil-design-eng", "diseno", "carpeta", "Detalles y animaciones que se notan", "The details and motion people notice", "Detalhes e animações que fazem diferença"),
    ("ui-ux-pro-max", "diseno", "licencia:@licencias/LICENSE-ui-ux-pro-max", "Colores, letras y estilos para cada proyecto", "Colors, fonts and styles for each project", "Cores, fontes e estilos para cada projeto"),
    ("web-design-guidelines", "diseno", "descargar:vercel-labs/agent-skills/skills/web-design-guidelines", "Revisa que una web cumpla las buenas prácticas", "Checks a site against best practices", "Confere se um site segue as boas práticas"),
    ("vercel-react-native-skills", "diseno", "descargar:vercel-labs/agent-skills/skills/react-native-skills", "Apps de móvil con React Native", "Mobile apps with React Native", "Apps de celular com React Native"),
    ("playwright-webs", "diseno", "propia", "Prueba y captura webs en cualquier navegador", "Tests and captures sites in any browser", "Testa e captura sites em qualquer navegador"),
    # ---- imagen, vídeo y sonido ----
    ("imagenes-nano-banana", "medios", "propia", "Crea imágenes con inteligencia artificial", "Creates images with AI", "Cria imagens com inteligência artificial"),
    ("videos-ia-kie", "medios", "propia", "Crea vídeos con inteligencia artificial", "Creates videos with AI", "Cria vídeos com inteligência artificial"),
    ("musica-suno-kie", "medios", "propia", "Crea música para tus vídeos", "Creates music for your videos", "Cria música para seus vídeos"),
    ("efectos-sonido", "medios", "propia", "Busca efectos de sonido y los mezcla", "Finds sound effects and mixes them", "Busca efeitos sonoros e mixa"),
    ("reels-hyperframes-gsap", "medios", "propia", "Reels con gráficos animados", "Reels with animated graphics", "Reels com gráficos animados"),
    ("humanizer", "marketing", "carpeta", "Que los textos suenen a persona, no a máquina", "Makes text sound human, not machine-made", "Faz os textos soarem humanos, não de máquina"),
    ("otras-herramientas", "medios", "propia", "Editores de vídeo, audio y 3D que sabe usar", "Video, audio and 3D tools it knows how to use", "Editores de vídeo, áudio e 3D que ele sabe usar"),
    # ---- documentos y oficina (las de claude.ai) ----
    ("docx", "oficina", "anthropic", "Crea y edita documentos de Word", "Creates and edits Word documents", "Cria e edita documentos do Word"),
    ("xlsx", "oficina", "anthropic", "Hojas de cálculo de Excel con fórmulas", "Excel spreadsheets with formulas", "Planilhas do Excel com fórmulas"),
    ("pptx", "oficina", "anthropic", "Presentaciones de PowerPoint", "PowerPoint presentations", "Apresentações do PowerPoint"),
    ("pdf", "oficina", "anthropic", "Lee, une, firma y rellena PDF", "Reads, merges, signs and fills PDFs", "Lê, junta, assina e preenche PDF"),
    ("google-workspace", "oficina", "anthropic", "Documentos, hojas y presentaciones de Google", "Google Docs, Sheets and Slides", "Documentos, planilhas e apresentações do Google"),
    ("docs", "oficina", "anthropic", "Documentos vivos que se editan entre varios", "Living documents you edit together", "Documentos vivos editados em conjunto"),
    ("deep-research", "oficina", "anthropic", "Investiga a fondo un tema con fuentes", "Researches a topic in depth, with sources", "Pesquisa um tema a fundo, com fontes"),
    ("morning", "oficina", "anthropic", "Te prepara el resumen de cada mañana", "Prepares your morning briefing", "Prepara o seu resumo de cada manhã"),
    ("setup-writing-style", "oficina", "anthropic", "Aprende cómo escribes tú", "Learns how you write", "Aprende como você escreve"),
    ("import-memory", "oficina", "anthropic", "Trae lo que otra IA sabía de ti", "Brings over what another AI knew about you", "Traz o que outra IA sabia sobre você"),
    # ---- programas y sistemas ----
    ("skill-creator", "tecnica", "anthropic", "Crea habilidades nuevas para Claude", "Creates new skills for Claude", "Cria novas habilidades para o Claude"),
    ("built-in-browser", "tecnica", "anthropic", "Navega por webs desde Claude", "Browses websites from Claude", "Navega em sites pelo Claude"),
    ("chrome-browser", "tecnica", "anthropic", "Maneja tu Chrome", "Drives your Chrome", "Controla o seu Chrome"),
    ("computer-use", "tecnica", "anthropic", "Usa programas del ordenador como una persona", "Uses desktop programs like a person would", "Usa programas do computador como uma pessoa"),
    ("claude-en-programas", "tecnica", "propia", "Mete a Claude dentro de tus programas y bots", "Puts Claude inside your programs and bots", "Coloca o Claude dentro dos seus programas e bots"),
    ("bot-whatsapp", "tecnica", "propia", "Monta un bot de WhatsApp para tu negocio", "Builds a WhatsApp bot for your business", "Monta um bot de WhatsApp para o seu negócio"),
    ("android-adb", "tecnica", "propia", "Maneja tu móvil Android desde el ordenador", "Controls your Android phone from the computer", "Controla seu Android pelo computador"),
    ("servidores-despliegue", "tecnica", "propia", "Sube y vigila webs en un servidor", "Deploys and monitors sites on a server", "Publica e monitora sites num servidor"),
    ("cerebro-proyecto", "tecnica", "propia", "Apunta lo hecho para no perder el hilo", "Keeps notes so nothing gets lost", "Anota o que foi feito para não perder o fio"),
    ("reverse-skill", "tecnica", "propia", "Analiza programas y la seguridad de tus sistemas", "Analyzes software and your systems' security", "Analisa programas e a segurança dos seus sistemas"),
]

datos = {"grupos": GRUPOS, "habilidades": [
    {"id": i, "grupo": g, "origen": o, "para": {"es": es, "en": en, "pt": pt}} for i, g, o, es, en, pt in H]}
ids = [h["id"] for h in datos["habilidades"]]
assert len(ids) == len(set(ids)), "repetidas"
assert not any(i.startswith("seed-") for i in ids), "las de inversores quedan fuera"
(AQUI / "catalogo.json").write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(f"catalogo.json: {len(ids)} habilidades")
