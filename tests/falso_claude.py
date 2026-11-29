"""Claude de mentira para las pruebas: responde por stream-json, una línea por pregunta."""
import json
import os
import sys
import time

# una conversación caducada: Claude Code sale al momento sin responder
if "--resume" in sys.argv and sys.argv[sys.argv.index("--resume") + 1] == "caducada":
    sys.exit(1)
sys.stdin.reconfigure(encoding="utf-8")
sys.stdout.reconfigure(encoding="utf-8")
ECO = "--replay-user-messages" in sys.argv
for linea in sys.stdin:
    m = json.loads(linea)
    t = m["message"]["content"][0]["text"]
    if ECO:
        print(json.dumps({"type": "user", "uuid": m.get("uuid"), "message": m["message"]}), flush=True)
    if t == "duerme":
        time.sleep(30)
    if t == "lento":
        time.sleep(1)
    if t == "muere":
        sys.exit(1)
    print(json.dumps({"type": "result", "is_error": False, "result": f"Hecho: {t} ({os.getpid()})",
                      "session_id": "ses-9"}), flush=True)
    if t == "con-aviso":  # una tarea en segundo plano acaba después y Claude «contesta» a su aviso
        print(json.dumps({"type": "result", "is_error": False, "result": "No response requested.",
                          "session_id": "ses-9"}), flush=True)
