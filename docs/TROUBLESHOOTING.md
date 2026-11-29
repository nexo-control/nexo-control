# When something doesn't work

Most problems show up in `nexo.log`, in the NexoControl folder. Open it with Notepad and read the last lines.

To restart NexoControl, run `.venv\Scripts\pythonw iniciar.pyw --apagar` in the folder (or just restart the PC), then
open NexoControl from the Start menu.

## It doesn't hear me
- If it says "There's no microphone connected", Windows sees no active microphone. Plug one in, or check
  Settings > System > Sound > Input, then restart NexoControl. You can always type instead.
- It picks the first active microphone that Windows reports. If you have several (a webcam and a headset, say),
  disable the one you don't use in the Sound settings.
- Say the wake word first ("Nexo" by default, or the one you chose in the setup), then what you want. Or press
  **Ctrl+F12** and talk without the wake word.
- If it hears you but gets words wrong, try the free Groq transcription (see the install guide): it uses a larger
  Whisper model. The audio leaves your PC when you turn it on.

## "I can't think right now" or "I'm taking too long"
Those messages come from Claude Code, which NexoControl runs in the background.
- Check that Claude Code works on its own: open a terminal, run `claude`, and ask it something. If it asks you to
  sign in, type `/login`.
- "I've hit the Claude usage limit" means your Claude plan reached its limit for now. It resets on its own; the
  usage meter on the screen says when.
- A request has 120 seconds. Long jobs can run out of time; ask for them in smaller steps.
- If answers stop making sense, press **Start over** to begin a new conversation.

## The phone doesn't connect
- The phone app always goes through your own small server, even at home. If you haven't run
  `herramientas\preparar_vps.py` yet, the phone can't connect.
- After changing the server, restart NexoControl and link the phone again (**Link phone** on the PC screen).
- If the PC is asleep or off, the phone can't reach it.

## Nothing opens when I start it
- Look at `nexo.log`. If it shows an error about port 47400 being in use, another copy is already running: run `iniciar.pyw --apagar`
  and start it again.
- If Python or the speech model is missing, run `instalar.ps1` again. It only installs what is missing and keeps
  your settings.

## Still stuck
Open an issue on GitHub with the last 30 lines of `nexo.log`. Remove any email addresses or names first.

---

# Cuando algo no funciona

Casi todos los problemas aparecen en `nexo.log`, en la carpeta de NexoControl. Ábrelo con el Bloc de notas y mira
las últimas líneas.

Para reiniciar NexoControl, ejecuta `.venv\Scripts\pythonw iniciar.pyw --apagar` en la carpeta (o reinicia el PC) y
ábrelo otra vez desde el menú Inicio.

## No me oye
- Si dice «No hay ningún micrófono conectado», Windows no ve ningún micrófono activo. Conecta uno o revisa
  Configuración > Sistema > Sonido > Entrada y reinicia NexoControl. Siempre puedes escribir.
- Usa el primer micrófono activo que da Windows. Si tienes varios (la webcam y unos cascos, por ejemplo),
  desactiva el que no uses en la configuración de sonido.
- Di primero la palabra para llamarlo («Nexo», o la que elegiste) y después lo que quieres. O pulsa **Ctrl+F12** y
  habla sin la palabra.
- Si te oye pero entiende mal, prueba la transcripción gratis de Groq (está en la guía de instalación): usa un
  modelo de Whisper más grande. Al activarla, el audio sale del PC.

## «Ahora mismo no puedo pensar» o «Estoy tardando demasiado»
Esos avisos vienen de Claude Code, que NexoControl usa por detrás.
- Comprueba que Claude Code funciona solo: abre una terminal, escribe `claude` y pregúntale algo. Si te pide
  entrar, escribe `/login`.
- «He llegado al límite de uso de Claude» quiere decir que tu plan de Claude llegó a su límite por ahora. Se
  renueva solo; el medidor de uso de la pantalla dice cuándo.
- Cada petición tiene 120 segundos. Los trabajos largos pueden pasarse; pídelos por partes.
- Si las respuestas dejan de tener sentido, pulsa **Empezar de nuevo** para abrir una conversación nueva.

## El móvil no se conecta
- La app del móvil pasa siempre por tu propio servidor pequeño, también en casa. Si todavía no has ejecutado
  `herramientas\preparar_vps.py`, el móvil no puede conectarse.
- Después de cambiar el servidor, reinicia NexoControl y vuelve a vincular el móvil (**Vincular móvil** en la
  pantalla del PC).
- Si el PC está suspendido o apagado, el móvil no llega a él.

## No se abre nada al arrancarlo
- Mira `nexo.log`. Si sale un error de que el puerto 47400 está en uso, ya hay otra copia en marcha: ejecuta `iniciar.pyw --apagar`
  y arráncalo otra vez.
- Si falta Python o el modelo de voz, vuelve a ejecutar `instalar.ps1`. Instala solo lo que falta y conserva tu
  configuración.

## Si sigue sin funcionar
Abre una incidencia en GitHub con las últimas 30 líneas de `nexo.log`. Antes, quita los correos o nombres que
aparezcan.
